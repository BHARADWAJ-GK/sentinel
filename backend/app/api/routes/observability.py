from datetime import datetime, timedelta, timezone
import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from app.core.security import get_current_user
from app.db.database import get_db_session
from app.models.database import LLMTrace, Violation

logger = structlog.get_logger()
router = APIRouter()

@router.get("/health")
async def system_health(db: AsyncSession = Depends(get_db_session)):
    from app.core.config import settings
    results = {}
    try:
        await db.execute(select(func.now())); results["postgresql"] = {"status":"healthy"}
    except Exception as e: results["postgresql"] = {"status":"unhealthy","error":str(e)}
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL); await r.ping(); await r.aclose()
        results["redis"] = {"status":"healthy"}
    except Exception as e: results["redis"] = {"status":"unhealthy","error":str(e)}
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get(f"{settings.OPA_URL}/health",timeout=aiohttp.ClientTimeout(total=2)) as r:
                results["opa"] = {"status":"healthy" if r.status==200 else "unhealthy"}
    except Exception: results["opa"] = {"status":"unreachable"}
    try:
        from app.rag.pipeline import rag_pipeline
        stats = rag_pipeline.get_stats()
        results["chromadb"] = {"status":"healthy","documents":stats["total_documents"]}
    except Exception as e: results["chromadb"] = {"status":"unhealthy","error":str(e)}
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get(f"{settings.OLLAMA_BASE_URL}/api/tags",timeout=aiohttp.ClientTimeout(total=3)) as r:
                models = (await r.json()).get("models",[])
                results["ollama"] = {"status":"healthy","models":[m["name"] for m in models[:5]]}
    except Exception as e: results["ollama"] = {"status":"unreachable","error":str(e)}
    overall = "healthy" if all(v.get("status")=="healthy" for v in results.values()) else "degraded"
    return {"overall_status":overall,"timestamp":datetime.now(timezone.utc).isoformat(),"services":results}

@router.get("/metrics/overview")
async def overview_metrics(user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    now = datetime.now(timezone.utc)
    h24 = now - timedelta(hours=24); d7 = now - timedelta(days=7)
    tc  = (await db.execute(select(func.count()).select_from(LLMTrace))).scalar() or 0
    c24 = (await db.execute(select(func.count()).select_from(LLMTrace).where(LLMTrace.created_at>=h24))).scalar() or 0
    tv  = (await db.execute(select(func.count()).select_from(Violation))).scalar() or 0
    v24 = (await db.execute(select(func.count()).select_from(Violation).where(Violation.created_at>=h24))).scalar() or 0
    crit= (await db.execute(select(func.count()).select_from(Violation).where(and_(Violation.severity=="critical",Violation.created_at>=d7)))).scalar() or 0
    avg = (await db.execute(select(func.avg(LLMTrace.latency_ms)).where(LLMTrace.created_at>=h24))).scalar() or 0
    pii = (await db.execute(select(func.count()).select_from(LLMTrace).where(and_(LLMTrace.pii_detected==True,LLMTrace.created_at>=h24)))).scalar() or 0
    blk = (await db.execute(select(func.count()).select_from(LLMTrace).where(and_(LLMTrace.governance_passed==False,LLMTrace.created_at>=h24)))).scalar() or 0
    score = max(0, 100 - v24*2 - crit*10)
    return {"total_llm_calls":tc,"llm_calls_24h":c24,"total_violations":tv,"violations_24h":v24,
        "critical_violations_7d":crit,"avg_latency_ms_24h":round(avg,2),"pii_detections_24h":pii,
        "blocked_requests_24h":blk,"block_rate_percent":round(blk/max(c24,1)*100,1),
        "compliance_score":round(score,1),"timestamp":now.isoformat()}

@router.get("/traces/recent")
async def recent_traces(limit: int=Query(20), user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    rows = (await db.execute(select(LLMTrace).order_by(LLMTrace.created_at.desc()).limit(limit))).scalars().all()
    return [{"id":t.id,"agent_name":t.agent_name,"model_name":t.model_name,"latency_ms":t.latency_ms,
        "governance_passed":t.governance_passed,"pii_detected":t.pii_detected,
        "injection_detected":t.injection_detected,"rag_relevance_score":t.rag_relevance_score,
        "created_at":str(t.created_at)} for t in rows]
