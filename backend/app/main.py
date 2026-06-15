from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from app.core.config import settings
from app.db.database import create_all_tables
from app.api.routes import agents, governance, observability, auth, rag

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("sentinel.starting", version=settings.APP_VERSION)
    await create_all_tables()
    from app.governance.pii_detector import pii_detector  # noqa
    from app.governance.security_scanner import security_scanner  # noqa
    from app.rag.pipeline import rag_pipeline  # noqa
    logger.info("sentinel.ready — http://localhost:8000/docs")
    yield
    logger.info("sentinel.stopped")

app = FastAPI(
    title="SENTINEL AI Governance Platform",
    description="Autonomous Enterprise AI Governance, Observability & Multi-Agent Orchestration. 100% free & open-source.",
    version=settings.APP_VERSION,
    docs_url="/docs", redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

Instrumentator().instrument(app).expose(app, endpoint="/metrics")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    import time
    start = time.time()
    response = await call_next(request)
    ms = (time.time() - start) * 1000
    logger.info("req", method=request.method, path=request.url.path,
                status=response.status_code, ms=round(ms, 2))
    response.headers["X-Response-Time"] = f"{ms:.2f}ms"
    return response

@app.exception_handler(Exception)
async def global_exc(request: Request, exc: Exception):
    logger.error("unhandled", path=request.url.path, error=str(exc))
    return JSONResponse(content={"error": "Internal server error"}, status_code=500)

@app.exception_handler(HTTPException)
async def http_exc(request: Request, exc: HTTPException):
    return JSONResponse(content={"error": exc.detail}, status_code=exc.status_code)

app.include_router(auth.router,          prefix="/v1/auth",          tags=["Auth"])
app.include_router(agents.router,        prefix="/v1/agents",        tags=["Agents"])
app.include_router(governance.router,    prefix="/v1/governance",    tags=["Governance"])
app.include_router(observability.router, prefix="/v1/observability", tags=["Observability"])
app.include_router(rag.router,           prefix="/v1/rag",           tags=["RAG"])

@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy", "service": settings.APP_NAME, "version": settings.APP_VERSION}

@app.get("/", tags=["Root"])
async def root():
    return {"service": "SENTINEL", "version": settings.APP_VERSION, "docs": "/docs", "health": "/health"}
