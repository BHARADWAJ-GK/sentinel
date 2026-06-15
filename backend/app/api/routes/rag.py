from typing import Optional
import structlog
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from app.core.security import get_current_user
from app.rag.pipeline import rag_pipeline

logger = structlog.get_logger()
router = APIRouter()

class QueryRequest(BaseModel):
    query: str; top_k: int = 5

class DocumentAdd(BaseModel):
    content: str; source: str; metadata: Optional[dict] = None

@router.post("/query")
async def query_rag(req: QueryRequest, user: dict = Depends(get_current_user)):
    if not req.query.strip(): raise HTTPException(400, "Query cannot be empty")
    result = await rag_pipeline.retrieve(query=req.query, top_k=req.top_k)
    return {"query": req.query,
        "chunks": [{"id": c.document_id, "content": c.content, "source": c.source,
            "relevance_score": c.relevance_score, "metadata": c.metadata} for c in result.chunks],
        "quality_metrics": result.quality_metrics,
        "total_documents_available": result.total_chunks_available}

@router.post("/documents", status_code=201)
async def add_documents(docs: list[DocumentAdd], user: dict = Depends(get_current_user)):
    if not docs: raise HTTPException(400, "No documents provided")
    count = await rag_pipeline.add_documents(
        [{"content": d.content, "source": d.source, "metadata": d.metadata or {}} for d in docs])
    return {"message": f"Added {count} documents", "total": rag_pipeline.get_stats()["total_documents"]}

@router.post("/upload", status_code=201)
async def upload_file(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    if not file.filename.endswith((".txt", ".md")):
        raise HTTPException(400, "Only .txt and .md files supported")
    text = (await file.read()).decode("utf-8", errors="replace")
    chunk_size, overlap, chunks = 500, 100, []
    for i in range(0, len(text), chunk_size - overlap):
        c = text[i:i + chunk_size].strip()
        if c: chunks.append({"content": c, "source": file.filename, "metadata": {"chunk": len(chunks)}})
    count = await rag_pipeline.add_documents(chunks)
    return {"message": f"Ingested {count} chunks from {file.filename}"}

@router.get("/stats")
async def rag_stats(user: dict = Depends(get_current_user)):
    return rag_pipeline.get_stats()

@router.post("/demo/seed")
async def seed_demo(user: dict = Depends(get_current_user)):
    docs = [
        {"content": "SENTINEL AI Governance Policy v1.0: All LLM requests must be scanned for PII before processing. Under EU AI Act Article 10, Personally Identifiable Information including names, emails, phone numbers, and SSNs must never be included in prompts sent to language models. Violations trigger automatic redaction and audit logging.", "source": "sentinel_policy.pdf"},
        {"content": "Data Retention Policy: All AI-generated content and metadata must be retained for 365 days. Audit logs are immutable and must not be modified. This satisfies SOC 2 Type II CC7 requirements for system operations monitoring and EU AI Act Article 12 mandatory logging.", "source": "data_retention.pdf"},
        {"content": "NIST AI Risk Management Framework: The GOVERN function requires documented AI policies and accountability. MAP identifies AI risks in context. MEASURE quantifies and analyzes risks. MANAGE prioritizes and responds to risks. All four functions must be implemented for full NIST AI RMF compliance.", "source": "nist_ai_rmf.pdf"},
        {"content": "EU AI Act Compliance: Article 9 requires a risk management system maintained throughout the AI lifecycle. Article 10 requires training data governance and quality controls. Article 12 requires automatic event logging for high-risk AI systems. Article 13 requires transparency obligations to users about AI system capabilities and limitations.", "source": "eu_ai_act.pdf"},
        {"content": "Incident Response for AI Systems: Critical governance violations must be reported within 1 hour. Root cause analysis must complete within 72 hours. Repeated violations require mandatory policy review and OPA Rego rule updates. All incidents are logged to the immutable audit trail in PostgreSQL.", "source": "incident_response.pdf"},
        {"content": "Prompt Injection Prevention: All user inputs must be scanned using semantic similarity against known attack vectors before processing. Structural regex patterns detect direct injection attempts. Similarity scores above 0.85 trigger automatic blocking. All detections are logged with full evidence for security review.", "source": "security_policy.pdf"},
    ]
    count = await rag_pipeline.add_documents(docs)
    return {"message": f"Seeded {count} governance documents", "total": rag_pipeline.get_stats()["total_documents"]}
