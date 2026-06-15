import time
from contextlib import contextmanager
import structlog
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from prometheus_client import Counter, Histogram, Gauge

logger = structlog.get_logger()

llm_calls_total = Counter("sentinel_llm_calls_total", "Total LLM calls", ["model", "agent", "status"])
violations_total = Counter("sentinel_violations_total", "Violations detected", ["violation_type", "severity", "framework"])
llm_latency_seconds = Histogram("sentinel_llm_latency_seconds", "LLM latency", ["model", "agent"], buckets=[0.1,0.5,1.0,2.0,5.0,10.0,30.0,60.0])
llm_tokens_used = Counter("sentinel_llm_tokens_total", "Tokens used", ["model", "token_type"])
rag_relevance_score = Histogram("sentinel_rag_relevance_score", "RAG relevance", buckets=[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0])
active_workflows = Gauge("sentinel_active_workflows", "Active workflows")
policy_evaluations_total = Counter("sentinel_policy_evaluations_total", "OPA evaluations", ["policy_name", "result"])
pii_detections_total = Counter("sentinel_pii_detections_total", "PII detections", ["entity_type"])
security_threats_total = Counter("sentinel_security_threats_total", "Security threats", ["threat_type", "severity"])

def setup_telemetry() -> trace.Tracer:
    from app.core.config import settings
    resource = Resource.create({"service.name": settings.OTEL_SERVICE_NAME, "service.version": settings.APP_VERSION})
    provider = TracerProvider(resource=resource)
    try:
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
        exporter = OTLPSpanExporter(endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True)
        provider.add_span_processor(BatchSpanProcessor(exporter))
    except Exception as e:
        logger.warning("telemetry.jaeger_unavailable", error=str(e))
    trace.set_tracer_provider(provider)
    return trace.get_tracer("sentinel-backend")

tracer = setup_telemetry()

@contextmanager
def llm_span(operation: str, model: str, agent: str):
    start = time.time()
    active_workflows.inc()
    with tracer.start_as_current_span(f"llm.{operation}") as span:
        span.set_attribute("llm.model", model)
        span.set_attribute("llm.agent", agent)
        try:
            yield span
            elapsed = time.time() - start
            llm_calls_total.labels(model=model, agent=agent, status="success").inc()
            llm_latency_seconds.labels(model=model, agent=agent).observe(elapsed)
        except Exception as e:
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))
            llm_calls_total.labels(model=model, agent=agent, status="error").inc()
            raise
        finally:
            active_workflows.dec()

@contextmanager
def governance_span(check_name: str, framework: str = "INTERNAL"):
    with tracer.start_as_current_span(f"governance.{check_name}") as span:
        span.set_attribute("governance.check", check_name)
        span.set_attribute("governance.framework", framework)
        yield span

def record_violation(violation_type: str, severity: str, framework: str, details: dict):
    violations_total.labels(violation_type=violation_type, severity=severity, framework=framework).inc()
    span = trace.get_current_span()
    if span:
        span.add_event("governance.violation", attributes={"violation.type": violation_type, "violation.severity": severity})
    logger.warning("governance.violation", type=violation_type, severity=severity, framework=framework)

def record_pii_detection(entity_types: list, count: int):
    for t in entity_types:
        pii_detections_total.labels(entity_type=t).inc(count)

def record_security_threat(threat_type: str, severity: str):
    security_threats_total.labels(threat_type=threat_type, severity=severity).inc()

def record_policy_evaluation(policy_name: str, allowed: bool):
    policy_evaluations_total.labels(policy_name=policy_name, result="allow" if allowed else "deny").inc()
