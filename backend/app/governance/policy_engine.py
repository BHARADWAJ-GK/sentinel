import time
from dataclasses import dataclass, field
from typing import Optional
import aiohttp
import structlog
from app.core.telemetry import governance_span, record_policy_evaluation

logger = structlog.get_logger()

@dataclass
class PolicyInput:
    prompt: str
    response: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    agent_name: str = "unknown"
    model_name: str = "unknown"
    context: dict = field(default_factory=dict)
    pii_detected: bool = False
    pii_entities: list = field(default_factory=list)
    injection_score: float = 0.0
    rag_relevance_score: float = 1.0

@dataclass
class PolicyDecision:
    allowed: bool
    violations: list = field(default_factory=list)
    required_actions: list = field(default_factory=list)
    risk_level: str = "low"
    policy_name: str = "default"
    evaluation_time_ms: float = 0.0
    opa_raw_response: Optional[dict] = None

class PolicyEngine:
    def __init__(self):
        from app.core.config import settings
        self.opa_url = settings.OPA_URL
        self.policy_path = settings.OPA_POLICY_PATH

    async def evaluate(self, policy_input: PolicyInput, policy_name: str = "governance") -> PolicyDecision:
        start = time.time()
        with governance_span(f"opa-policy-{policy_name}", "INTERNAL") as span:
            body = {"input": {
                "prompt": policy_input.prompt, "response": policy_input.response or "",
                "user_id": policy_input.user_id or "anonymous",
                "agent_name": policy_input.agent_name, "model_name": policy_input.model_name,
                "pii_detected": policy_input.pii_detected, "pii_entities": policy_input.pii_entities,
                "injection_score": policy_input.injection_score,
                "rag_relevance_score": policy_input.rag_relevance_score,
            }}
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"{self.opa_url}{self.policy_path}/{policy_name}",
                        json=body, timeout=aiohttp.ClientTimeout(total=5.0)
                    ) as resp:
                        elapsed = (time.time() - start) * 1000
                        if resp.status != 200:
                            return PolicyDecision(allowed=True, risk_level="unknown")
                        data = await resp.json()
                        decision = self._parse(data, policy_name, elapsed)
                        record_policy_evaluation(policy_name, decision.allowed)
                        return decision
            except Exception as e:
                logger.warning("policy_engine.opa_unreachable", error=str(e))
                return PolicyDecision(allowed=True, violations=[{"type": "opa_unreachable"}], risk_level="unknown")

    def _parse(self, data: dict, policy_name: str, elapsed_ms: float) -> PolicyDecision:
        r = data.get("result", {})
        allowed = r.get("allow", True)
        violations = r.get("violations", [])
        risk_level = r.get("risk_level", "low")
        if violations:
            crit = [v for v in violations if v.get("severity") in ["critical"]]
            if crit: allowed = False; risk_level = "critical"
        return PolicyDecision(allowed=allowed, violations=violations,
            required_actions=r.get("required_actions", []),
            risk_level=risk_level, policy_name=policy_name,
            evaluation_time_ms=round(elapsed_ms, 2), opa_raw_response=r)

    async def health_check(self) -> dict:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.opa_url}/health", timeout=aiohttp.ClientTimeout(total=2.0)) as resp:
                    return {"status": "healthy" if resp.status == 200 else "unhealthy", "opa_url": self.opa_url}
        except Exception:
            return {"status": "unreachable", "opa_url": self.opa_url}

policy_engine = PolicyEngine()
