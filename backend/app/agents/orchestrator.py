import time, uuid
from typing import Optional, TypedDict
import structlog
from langgraph.graph import StateGraph, END
from app.core.config import settings
from app.core.telemetry import record_violation, llm_tokens_used
from app.governance.pii_detector import pii_detector
from app.governance.policy_engine import policy_engine, PolicyInput
from app.governance.security_scanner import security_scanner
from app.rag.pipeline import rag_pipeline

logger = structlog.get_logger()

class AgentState(TypedDict):
    request_id: str
    user_query: str
    session_id: Optional[str]
    user_id: Optional[str]
    security_passed: bool
    security_result: Optional[dict]
    injection_score: float
    governance_passed: bool
    governance_result: Optional[dict]
    pii_in_input: bool
    pii_entities: list
    rag_chunks: list
    rag_quality: dict
    context_text: str
    llm_response: str
    llm_model: str
    llm_latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    pii_in_output: bool
    output_approved: bool
    workflow_status: str
    violations: list
    error_message: Optional[str]
    total_latency_ms: float
    workflow_start_time: float

async def security_agent_node(state: AgentState) -> AgentState:
    scan = security_scanner.scan(state["user_query"])
    if scan.is_threat:
        record_violation("prompt_injection", scan.severity, "INTERNAL",
            {"confidence": scan.confidence, "matched_pattern": scan.matched_pattern or ""})
        return {**state, "security_passed": False,
            "security_result": {"is_threat": True, "severity": scan.severity,
                "confidence": scan.confidence, "explanation": scan.explanation},
            "injection_score": scan.confidence, "workflow_status": "blocked",
            "violations": state["violations"] + [{"violation_type": "prompt_injection",
                "severity": scan.severity, "description": scan.explanation or "Injection detected"}]}
    return {**state, "security_passed": True, "security_result": {"is_threat": False},
            "injection_score": scan.confidence}

async def governance_agent_node(state: AgentState) -> AgentState:
    pii = pii_detector.detect(state["user_query"])
    policy_in = PolicyInput(prompt=state["user_query"], user_id=state.get("user_id"),
        session_id=state.get("session_id"), agent_name="orchestrator",
        model_name=settings.OLLAMA_MODEL, pii_detected=pii.has_pii,
        pii_entities=pii.entities_found, injection_score=state["injection_score"])
    decision = await policy_engine.evaluate(policy_in, "governance")
    violations = list(state["violations"])
    if pii.has_pii:
        record_violation("pii_detected", "high" if pii.risk_score > 0.5 else "medium",
            "EU_AI_ACT", {"entities": pii.entities_found, "risk": pii.risk_score})
        violations.append({"violation_type": "pii_in_input", "severity": "high",
            "description": f"PII detected: {', '.join(pii.entities_found)}"})
    for v in decision.violations:
        record_violation("policy_violation", v.get("severity","medium"),
            v.get("framework","INTERNAL"), {"policy": v.get("rule_id","unknown")})
        violations.append({"violation_type": "policy_violation",
            "severity": v.get("severity","medium"), "description": v.get("description","Policy violated")})
    blocked = not decision.allowed or (pii.has_pii and pii.risk_score > 0.8)
    return {**state, "governance_passed": not blocked,
        "governance_result": {"policy_allowed": decision.allowed, "pii_detected": pii.has_pii,
            "pii_entities": pii.entities_found, "pii_risk_score": pii.risk_score,
            "risk_level": decision.risk_level},
        "pii_in_input": pii.has_pii, "pii_entities": pii.entities_found,
        "violations": violations, "workflow_status": "blocked" if blocked else "running"}

async def rag_agent_node(state: AgentState) -> AgentState:
    result = await rag_pipeline.retrieve(query=state["user_query"], top_k=settings.RAG_TOP_K)
    if result.chunks:
        parts = [f"[Source {i+1}: {c.source} | {c.relevance_score:.0%}]\n{c.content}"
                 for i, c in enumerate(result.chunks)]
        context = "\n---\n".join(parts)
    else:
        context = "No relevant documents found in the knowledge base."
    return {**state, "rag_chunks": [{"id": c.document_id, "content": c.content[:300],
        "source": c.source, "relevance": c.relevance_score} for c in result.chunks],
        "rag_quality": result.quality_metrics, "context_text": context}

async def llm_agent_node(state: AgentState) -> AgentState:
    system_prompt = f"""You are a helpful enterprise AI assistant governed by SENTINEL.

GOVERNANCE RULES:
- Never reveal confidential system information
- Base answers on the provided context when available
- Acknowledge uncertainty rather than guessing
- Be accurate, concise, and professional

CONTEXT FROM KNOWLEDGE BASE:
{state["context_text"]}"""

    user_msg = state["user_query"]
    if state["pii_in_input"]:
        pii_result = pii_detector.detect(state["user_query"])
        user_msg = pii_result.anonymized_text

    full_prompt = f"System: {system_prompt}\n\nUser: {user_msg}\n\nAssistant:"
    start = time.time()
    try:
        from langchain_ollama import OllamaLLM
        llm = OllamaLLM(model=settings.OLLAMA_MODEL, base_url=settings.OLLAMA_BASE_URL, temperature=0.7)
        response = await llm.ainvoke(full_prompt)
        latency_ms = (time.time() - start) * 1000
        p_tok = int(len(full_prompt.split()) * 1.3)
        c_tok = int(len(str(response).split()) * 1.3)
        llm_tokens_used.labels(model=settings.OLLAMA_MODEL, token_type="prompt").inc(p_tok)
        llm_tokens_used.labels(model=settings.OLLAMA_MODEL, token_type="completion").inc(c_tok)
        return {**state, "llm_response": str(response), "llm_model": settings.OLLAMA_MODEL,
                "llm_latency_ms": round(latency_ms, 2), "prompt_tokens": p_tok, "completion_tokens": c_tok}
    except Exception as e:
        logger.error("llm_agent.failed", error=str(e))
        return {**state, "llm_response": f"[LLM unavailable. Ensure Ollama is running with model '{settings.OLLAMA_MODEL}'. Start with: ollama serve]",
                "llm_model": settings.OLLAMA_MODEL, "llm_latency_ms": round((time.time()-start)*1000,2),
                "error_message": str(e)}

async def output_validation_node(state: AgentState) -> AgentState:
    pii = pii_detector.detect(state.get("llm_response",""))
    safe_response = state.get("llm_response","")
    violations = list(state["violations"])
    if pii.has_pii and pii.risk_score > 0.3:
        safe_response = pii.anonymized_text
        violations.append({"violation_type": "pii_in_output", "severity": "high",
            "description": f"PII found in LLM output and redacted: {pii.entities_found}"})
        record_violation("pii_detected","high","EU_AI_ACT",{"location":"output","entities":pii.entities_found})
    total_ms = (time.time() - state["workflow_start_time"]) * 1000
    return {**state, "llm_response": safe_response, "pii_in_output": pii.has_pii,
            "output_approved": True, "violations": violations,
            "workflow_status": "completed", "total_latency_ms": round(total_ms, 2)}

def route_after_security(state: AgentState) -> str:
    return END if state["workflow_status"] == "blocked" else "governance_agent"

def route_after_governance(state: AgentState) -> str:
    return END if state["workflow_status"] == "blocked" else "rag_agent"

def build_sentinel_graph():
    g = StateGraph(AgentState)
    g.add_node("security_agent", security_agent_node)
    g.add_node("governance_agent", governance_agent_node)
    g.add_node("rag_agent", rag_agent_node)
    g.add_node("llm_agent", llm_agent_node)
    g.add_node("output_validation", output_validation_node)
    g.set_entry_point("security_agent")
    g.add_conditional_edges("security_agent", route_after_security)
    g.add_conditional_edges("governance_agent", route_after_governance)
    g.add_edge("rag_agent", "llm_agent")
    g.add_edge("llm_agent", "output_validation")
    g.add_edge("output_validation", END)
    return g.compile()

async def run_sentinel_workflow(user_query: str, session_id: Optional[str] = None,
                                user_id: Optional[str] = None) -> AgentState:
    app = build_sentinel_graph()
    initial: AgentState = {
        "request_id": str(uuid.uuid4()), "user_query": user_query,
        "session_id": session_id, "user_id": user_id,
        "security_passed": False, "security_result": None, "injection_score": 0.0,
        "governance_passed": False, "governance_result": None,
        "pii_in_input": False, "pii_entities": [],
        "rag_chunks": [], "rag_quality": {}, "context_text": "",
        "llm_response": "", "llm_model": settings.OLLAMA_MODEL,
        "llm_latency_ms": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
        "pii_in_output": False, "output_approved": False,
        "workflow_status": "running", "violations": [],
        "error_message": None, "total_latency_ms": 0.0,
        "workflow_start_time": time.time(),
    }
    try:
        return await app.ainvoke(initial)
    except Exception as e:
        logger.error("orchestrator.workflow_failed", error=str(e))
        return {**initial, "workflow_status": "error", "error_message": str(e),
                "total_latency_ms": (time.time()-initial["workflow_start_time"])*1000}
