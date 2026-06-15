import asyncio, json
from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from pydantic import BaseModel
from app.core.security import get_current_user
from app.db.database import get_db_session
from app.models.database import LLMTrace, Violation, RegisteredAgent
from app.agents.orchestrator import run_sentinel_workflow

logger = structlog.get_logger()
router = APIRouter()

class WorkflowRequest(BaseModel):
    query: str; session_id: Optional[str] = None

class WorkflowResponse(BaseModel):
    request_id: str; response: str; workflow_status: str
    violations_count: int; violations: list
    security_passed: bool; governance_passed: bool; pii_detected: bool
    rag_chunks_used: int; rag_quality: dict
    llm_model: str; latency_ms: float; total_latency_ms: float

@router.post("/run", response_model=WorkflowResponse)
async def run_workflow(req: WorkflowRequest, bg: BackgroundTasks,
    user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db_session)):
    if not req.query.strip(): raise HTTPException(400, "Query cannot be empty")
    if len(req.query) > 10000: raise HTTPException(400, "Query too long")
    state = await run_sentinel_workflow(req.query, req.session_id, user.get("sub"))
    bg.add_task(_persist_trace, state, user.get("sub"))
    return WorkflowResponse(request_id=state["request_id"],
        response=state.get("llm_response","Request blocked by governance policy."),
        workflow_status=state["workflow_status"],
        violations_count=len(state["violations"]), violations=state["violations"],
        security_passed=state.get("security_passed",False),
        governance_passed=state.get("governance_passed",False),
        pii_detected=state.get("pii_in_input",False) or state.get("pii_in_output",False),
        rag_chunks_used=len(state.get("rag_chunks",[])),
        rag_quality=state.get("rag_quality",{}),
        llm_model=state.get("llm_model","unknown"),
        latency_ms=state.get("llm_latency_ms",0),
        total_latency_ms=state.get("total_latency_ms",0))

@router.post("/run/stream")
async def run_workflow_stream(req: WorkflowRequest, user: dict = Depends(get_current_user)):
    async def stream():
        try:
            yield "data: " + json.dumps({"type":"start","message":"Workflow started"}) + "\n\n"
            await asyncio.sleep(0)
            yield "data: " + json.dumps({"type":"stage","stage":"security_check","message":"Scanning..."}) + "\n\n"
            state = await run_sentinel_workflow(req.query, req.session_id, user.get("sub"))
            if not state.get("security_passed"):
                yield "data: " + json.dumps({"type":"blocked","message":"Security threat detected"}) + "\n\n"
                yield "data: " + json.dumps({"type":"done"}) + "\n\n"; return
            yield "data: " + json.dumps({"type":"stage","stage":"rag","message":f"Retrieved {len(state.get('rag_chunks',[]))} docs"}) + "\n\n"
            for word in state.get("llm_response","").split():
                yield "data: " + json.dumps({"type":"token","content":word+" "}) + "\n\n"
                await asyncio.sleep(0.01)
            yield "data: " + json.dumps({"type":"metadata","violations":len(state["violations"]),"latency_ms":state.get("total_latency_ms",0)}) + "\n\n"
            yield "data: " + json.dumps({"type":"done"}) + "\n\n"
        except Exception as e:
            yield "data: " + json.dumps({"type":"error","message":str(e)}) + "\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@router.get("/traces")
async def list_traces(limit: int=50, offset: int=0, user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    q = select(LLMTrace).order_by(desc(LLMTrace.created_at)).limit(limit).offset(offset)
    rows = (await db.execute(q)).scalars().all()
    total = (await db.execute(select(func.count()).select_from(LLMTrace))).scalar()
    return {"traces":[{"id":t.id,"trace_id":t.trace_id,"agent_name":t.agent_name,
        "model_name":t.model_name,"latency_ms":t.latency_ms,"governance_passed":t.governance_passed,
        "pii_detected":t.pii_detected,"injection_detected":t.injection_detected,
        "rag_relevance_score":t.rag_relevance_score,"created_at":str(t.created_at)} for t in rows],
        "total":total,"limit":limit,"offset":offset}

@router.get("/traces/{trace_id}")
async def get_trace(trace_id: str, user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    t = (await db.execute(select(LLMTrace).where(LLMTrace.id==trace_id))).scalar_one_or_none()
    if not t: raise HTTPException(404,"Trace not found")
    viols = (await db.execute(select(Violation).where(Violation.trace_id==trace_id))).scalars().all()
    return {"trace":{"id":t.id,"trace_id":t.trace_id,"agent_name":t.agent_name,"model_name":t.model_name,
        "latency_ms":t.latency_ms,"governance_passed":t.governance_passed,"pii_detected":t.pii_detected,
        "injection_detected":t.injection_detected,"rag_relevance_score":t.rag_relevance_score,
        "prompt_text":t.prompt_text,"response_text":t.response_text,
        "session_id":t.session_id,"user_id":t.user_id,"created_at":str(t.created_at)},
        "violations":[{"id":v.id,"violation_type":v.violation_type,"severity":v.severity,
            "framework":v.framework,"description":v.description,"created_at":str(v.created_at)} for v in viols]}

@router.get("/stats")
async def stats(user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    total = (await db.execute(select(func.count()).select_from(LLMTrace))).scalar() or 0
    viols = (await db.execute(select(func.count()).select_from(Violation))).scalar() or 0
    pii   = (await db.execute(select(func.count()).select_from(LLMTrace).where(LLMTrace.pii_detected==True))).scalar() or 0
    inj   = (await db.execute(select(func.count()).select_from(LLMTrace).where(LLMTrace.injection_detected==True))).scalar() or 0
    avg   = (await db.execute(select(func.avg(LLMTrace.latency_ms)).select_from(LLMTrace))).scalar() or 0
    return {"total_traces":total,"total_violations":viols,"pii_detections":pii,"injection_detections":inj,"avg_latency_ms":round(avg,2)}

@router.get("/registered")
async def list_agents(user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    rows = (await db.execute(select(RegisteredAgent))).scalars().all()
    return [{"id":a.id,"name":a.name,"description":a.description,"agent_type":a.agent_type,
        "model_name":a.model_name,"status":a.status,"total_calls":a.total_calls,
        "total_violations_caught":a.total_violations_caught} for a in rows]

async def _persist_trace(state: dict, user_id: str):
    try:
        from app.db.database import AsyncSessionLocal
        async with AsyncSessionLocal() as sess:
            trace = LLMTrace(trace_id=state.get("request_id",""), span_id=state.get("request_id","")[:16],
                agent_name="orchestrator", model_name=state.get("llm_model","unknown"),
                prompt_tokens=state.get("prompt_tokens",0), completion_tokens=state.get("completion_tokens",0),
                latency_ms=state.get("llm_latency_ms",0), prompt_text=state.get("user_query","")[:2000],
                response_text=state.get("llm_response","")[:4000], rag_query=state.get("user_query","")[:500],
                rag_relevance_score=state.get("rag_quality",{}).get("relevance_score"),
                rag_chunks_retrieved=len(state.get("rag_chunks",[])),
                governance_passed=state.get("governance_passed",False),
                pii_detected=state.get("pii_in_input",False),
                injection_detected=not state.get("security_passed",True),
                session_id=state.get("session_id"), user_id=user_id)
            sess.add(trace); await sess.flush()
            for v in state.get("violations",[]):
                sess.add(Violation(trace_id=trace.id,
                    violation_type=v.get("violation_type",v.get("type","unknown")),
                    severity=v.get("severity","medium"), framework=v.get("framework","INTERNAL"),
                    description=v.get("description",str(v))))
            await sess.commit()
    except Exception as e:
        logger.error("persist_trace_failed", error=str(e))
