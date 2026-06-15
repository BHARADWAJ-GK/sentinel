from datetime import datetime, timedelta, timezone
from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, and_
from pydantic import BaseModel
from app.core.security import get_current_user, get_current_admin
from app.db.database import get_db_session
from app.models.database import Violation, GovernancePolicy, AuditLog, LLMTrace

logger = structlog.get_logger()
router = APIRouter()

class PolicyCreate(BaseModel):
    name: str; description: str; rego_policy: str; framework: str; severity: str = "high"

class ViolationReview(BaseModel):
    review_notes: str; remediation_action: Optional[str] = None

@router.get("/violations")
async def list_violations(limit: int=Query(50,le=200), offset: int=0,
    severity: Optional[str]=None, violation_type: Optional[str]=None,
    framework: Optional[str]=None, reviewed: Optional[bool]=None,
    user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    q = select(Violation).order_by(desc(Violation.created_at))
    if severity: q = q.where(Violation.severity==severity)
    if violation_type: q = q.where(Violation.violation_type==violation_type)
    if framework: q = q.where(Violation.framework==framework)
    if reviewed is not None: q = q.where(Violation.reviewed==reviewed)
    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar()
    rows = (await db.execute(q.limit(limit).offset(offset))).scalars().all()
    return {"violations":[{"id":v.id,"trace_id":v.trace_id,"violation_type":v.violation_type,
        "severity":v.severity,"framework":v.framework,"description":v.description,
        "evidence":v.evidence,"remediation_action":v.remediation_action,
        "remediation_applied":v.remediation_applied,"reviewed":v.reviewed,
        "review_notes":v.review_notes,"created_at":str(v.created_at)} for v in rows],
        "total":total,"limit":limit,"offset":offset}

@router.get("/violations/summary")
async def violation_summary(days: int=Query(30), user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    by_type = (await db.execute(select(Violation.violation_type,func.count().label("c")).where(Violation.created_at>=since).group_by(Violation.violation_type))).all()
    by_sev  = (await db.execute(select(Violation.severity,func.count().label("c")).where(Violation.created_at>=since).group_by(Violation.severity))).all()
    by_fw   = (await db.execute(select(Violation.framework,func.count().label("c")).where(Violation.created_at>=since).group_by(Violation.framework))).all()
    total   = (await db.execute(select(func.count()).select_from(Violation).where(Violation.created_at>=since))).scalar() or 0
    crit    = (await db.execute(select(func.count()).select_from(Violation).where(and_(Violation.created_at>=since,Violation.severity=="critical")))).scalar() or 0
    unrev   = (await db.execute(select(func.count()).select_from(Violation).where(and_(Violation.created_at>=since,Violation.reviewed==False)))).scalar() or 0
    return {"period_days":days,"total_violations":total,"critical_violations":crit,
        "unreviewed_violations":unrev,"by_type":{r[0]:r[1] for r in by_type},
        "by_severity":{r[0]:r[1] for r in by_sev},"by_framework":{r[0]:r[1] for r in by_fw}}

@router.put("/violations/{vid}/review")
async def review_violation(vid: str, data: ViolationReview, user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    v = (await db.execute(select(Violation).where(Violation.id==vid))).scalar_one_or_none()
    if not v: raise HTTPException(404,"Violation not found")
    v.reviewed=True; v.reviewed_by=user.get("sub"); v.review_notes=data.review_notes
    if data.remediation_action: v.remediation_action=data.remediation_action; v.remediation_applied=True
    db.add(AuditLog(actor_id=user.get("sub"),actor_type="user",action="violation_reviewed",resource_type="violation",resource_id=vid,framework="SOC2"))
    return {"message":"Reviewed","id":vid}

@router.get("/policies")
async def list_policies(user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    rows = (await db.execute(select(GovernancePolicy))).scalars().all()
    return [{"id":p.id,"name":p.name,"description":p.description,"framework":p.framework,
        "severity":p.severity,"is_active":p.is_active,"version":p.version,"created_at":str(p.created_at)} for p in rows]

@router.post("/policies", status_code=201)
async def create_policy(data: PolicyCreate, user: dict=Depends(get_current_admin), db: AsyncSession=Depends(get_db_session)):
    p = GovernancePolicy(name=data.name,description=data.description,rego_policy=data.rego_policy,
        framework=data.framework,severity=data.severity)
    db.add(p); await db.flush()
    return {"message":"Policy created","id":p.id}

@router.get("/compliance/report")
async def compliance_report(framework: str=Query("EU_AI_ACT"), days: int=Query(30),
    user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    total = (await db.execute(select(func.count()).select_from(LLMTrace).where(LLMTrace.created_at>=since))).scalar() or 0
    fw_viols = (await db.execute(select(func.count()).select_from(Violation).where(and_(Violation.framework==framework,Violation.created_at>=since)))).scalar() or 0
    crit = (await db.execute(select(func.count()).select_from(Violation).where(and_(Violation.framework==framework,Violation.severity=="critical",Violation.created_at>=since)))).scalar() or 0
    pii_ev = (await db.execute(select(func.count()).select_from(LLMTrace).where(and_(LLMTrace.pii_detected==True,LLMTrace.created_at>=since)))).scalar() or 0
    score = max(0.0, 100.0 - (fw_viols/max(total,1)*100) - crit*5) if total > 0 else 100.0
    articles = {
        "EU_AI_ACT":{"name":"EU Artificial Intelligence Act","articles":[
            {"id":"Art.9","title":"Risk Management","status":"compliant" if score>70 else "attention-required"},
            {"id":"Art.10","title":"Data Governance","status":"compliant" if pii_ev==0 else "attention-required"},
            {"id":"Art.12","title":"Record Keeping","status":"compliant"},
            {"id":"Art.13","title":"Transparency","status":"compliant"}]},
        "NIST_AI_RMF":{"name":"NIST AI Risk Management Framework","articles":[
            {"id":"GOVERN","title":"Governance","status":"compliant"},
            {"id":"MAP","title":"Risk Mapping","status":"compliant"},
            {"id":"MEASURE","title":"Risk Measurement","status":"compliant" if score>60 else "attention-required"},
            {"id":"MANAGE","title":"Risk Management","status":"compliant"}]},
        "SOC2":{"name":"SOC 2 Type II","articles":[
            {"id":"CC6","title":"Access Controls","status":"compliant"},
            {"id":"CC7","title":"System Operations","status":"compliant"},
            {"id":"CC9","title":"Risk Mitigation","status":"compliant" if score>50 else "attention-required"}]},
    }
    recs = []
    if score < 80: recs.append("Review and tighten OPA governance policies")
    if pii_ev > 0: recs.append(f"Investigate {pii_ev} PII incidents — enforce data minimization")
    if crit > 0: recs.append(f"Urgently remediate {crit} critical violations")
    if not recs: recs.append("Compliance posture is excellent. Continue monitoring.")
    return {"report_generated_at":datetime.now(timezone.utc).isoformat(),"framework":framework,
        "period_days":days,"compliance_score":round(score,1),"total_ai_operations":total,
        "framework_violations":fw_viols,"critical_violations":crit,"pii_incidents":pii_ev,
        "risk_level":"low" if score>80 else "medium" if score>50 else "high",
        "framework_details":articles.get(framework,{}),"recommendations":recs}

@router.get("/audit-logs")
async def get_audit_logs(limit: int=Query(100,le=500), offset: int=0,
    user: dict=Depends(get_current_user), db: AsyncSession=Depends(get_db_session)):
    rows = (await db.execute(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit).offset(offset))).scalars().all()
    return [{"id":l.id,"actor_id":l.actor_id,"actor_type":l.actor_type,"action":l.action,
        "resource_type":l.resource_type,"resource_id":l.resource_id,"details":l.details,
        "framework":l.framework,"created_at":str(l.created_at)} for l in rows]
