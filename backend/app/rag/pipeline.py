import hashlib, time
from dataclasses import dataclass, field
from typing import Optional
import structlog
from app.core.telemetry import rag_relevance_score

logger = structlog.get_logger()

@dataclass
class RetrievedChunk:
    document_id: str; content: str; source: str
    relevance_score: float; metadata: dict = field(default_factory=dict)

@dataclass
class RAGResult:
    query: str; chunks: list
    query_embedding_time_ms: float; retrieval_time_ms: float
    quality_metrics: dict; total_chunks_available: int

class RAGPipeline:
    def __init__(self):
        from app.core.config import settings
        self._settings = settings
        self.chroma_client = None
        self.collection = None
        self.embedding_model = None
        self._init()

    def _init(self):
        try:
            import chromadb
            from sentence_transformers import SentenceTransformer
            try:
                self.chroma_client = chromadb.HttpClient(host=self._settings.CHROMA_HOST, port=self._settings.CHROMA_PORT)
                self.chroma_client.heartbeat()
                logger.info("rag.chromadb_connected_http")
            except Exception:
                self.chroma_client = chromadb.Client()
                logger.info("rag.chromadb_in_memory")
            self.collection = self.chroma_client.get_or_create_collection(
                name=self._settings.CHROMA_COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
            self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("rag.pipeline_ready")
        except Exception as e:
            logger.error("rag.init_failed", error=str(e))

    def embed_text(self, text: str) -> list:
        if not self.embedding_model:
            return [0.0] * 384
        return self.embedding_model.encode(text, normalize_embeddings=True).tolist()

    async def add_documents(self, documents: list, batch_size: int = 100) -> int:
        if not self.collection:
            return 0
        added = 0
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i+batch_size]
            ids, embeddings, contents, metadatas = [], [], [], []
            for doc in batch:
                content = doc["content"]
                doc_id = hashlib.sha256(content.encode()).hexdigest()[:32]
                ids.append(doc_id); embeddings.append(self.embed_text(content))
                contents.append(content)
                metadatas.append({"source": doc.get("source","unknown"), **(doc.get("metadata") or {})})
            self.collection.upsert(ids=ids, embeddings=embeddings, documents=contents, metadatas=metadatas)
            added += len(batch)
        return added

    async def retrieve(self, query: str, top_k: int = None) -> RAGResult:
        k = top_k or self._settings.RAG_TOP_K
        if not self.collection or not self.embedding_model:
            return RAGResult(query=query, chunks=[], query_embedding_time_ms=0,
                retrieval_time_ms=0, quality_metrics={"relevance_score": 0.0}, total_chunks_available=0)
        t0 = time.time()
        q_emb = self.embed_text(query)
        embed_ms = (time.time() - t0) * 1000
        t1 = time.time()
        try:
            n = min(k, self.collection.count())
            if n == 0:
                return RAGResult(query=query, chunks=[], query_embedding_time_ms=round(embed_ms,2),
                    retrieval_time_ms=0, quality_metrics={"relevance_score":0.0}, total_chunks_available=0)
            res = self.collection.query(query_embeddings=[q_emb], n_results=n,
                include=["documents","metadatas","distances"])
            ret_ms = (time.time() - t1) * 1000
            chunks = []
            for i, doc in enumerate(res.get("documents",[[]])[0]):
                dist = res.get("distances",[[]])[0][i] if res.get("distances") else 1.0
                rel = max(0.0, 1.0 - (dist / 2.0))
                meta = res.get("metadatas",[[]])[0][i] if res.get("metadatas") else {}
                cid = res.get("ids",[[]])[0][i] if res.get("ids") else f"doc_{i}"
                chunks.append(RetrievedChunk(document_id=cid, content=doc,
                    source=meta.get("source","unknown"), relevance_score=round(rel,4), metadata=meta))
            if chunks:
                mean_rel = sum(c.relevance_score for c in chunks) / len(chunks)
                rag_relevance_score.observe(mean_rel)
            else:
                mean_rel = 0.0
            return RAGResult(query=query, chunks=chunks,
                query_embedding_time_ms=round(embed_ms,2), retrieval_time_ms=round(ret_ms,2),
                quality_metrics={"relevance_score": round(mean_rel,4),
                    "top_relevance": round(chunks[0].relevance_score,4) if chunks else 0.0,
                    "chunks_retrieved": len(chunks)},
                total_chunks_available=self.collection.count())
        except Exception as e:
            logger.error("rag.retrieval_error", error=str(e))
            return RAGResult(query=query, chunks=[], query_embedding_time_ms=round(embed_ms,2),
                retrieval_time_ms=0, quality_metrics={"relevance_score":0.0}, total_chunks_available=0)

    def score_faithfulness(self, response: str, retrieved_chunks: list) -> float:
        if not retrieved_chunks or not response or not self.embedding_model:
            return 0.5
        try:
            import numpy as np
            context = " ".join(c.content for c in retrieved_chunks)
            r_emb = self.embedding_model.encode(response, normalize_embeddings=True)
            c_emb = self.embedding_model.encode(context, normalize_embeddings=True)
            return round(float(max(0.0, min(1.0, np.dot(r_emb, c_emb)))), 4)
        except Exception:
            return 0.5

    def get_stats(self) -> dict:
        count = self.collection.count() if self.collection else 0
        return {"total_documents": count, "collection_name": self._settings.CHROMA_COLLECTION_NAME}

rag_pipeline = RAGPipeline()
