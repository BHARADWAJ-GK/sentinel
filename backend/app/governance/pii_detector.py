from dataclasses import dataclass, field
from typing import Optional
import structlog
from app.core.telemetry import record_pii_detection, governance_span

logger = structlog.get_logger()

MONITORED_ENTITIES = ["PERSON","EMAIL_ADDRESS","PHONE_NUMBER","CREDIT_CARD","IBAN_CODE",
                      "IP_ADDRESS","US_SSN","US_PASSPORT","US_BANK_NUMBER","DATE_TIME","LOCATION","URL"]
HIGH_SENS = {"US_SSN","CREDIT_CARD","US_PASSPORT","IBAN_CODE"}
MED_SENS  = {"EMAIL_ADDRESS","PHONE_NUMBER","US_BANK_NUMBER"}

@dataclass
class PIIDetectionResult:
    has_pii: bool
    entities_found: list
    risk_score: float
    anonymized_text: str
    details: list
    original_length: int

class PIIDetector:
    def __init__(self):
        logger.info("pii_detector.initializing")
        try:
            from presidio_analyzer import AnalyzerEngine
            from presidio_anonymizer import AnonymizerEngine
            self.analyzer = AnalyzerEngine()
            self.anonymizer = AnonymizerEngine()
            self._available = True
            logger.info("pii_detector.ready")
        except Exception as e:
            logger.warning("pii_detector.unavailable", error=str(e))
            self._available = False

    def detect(self, text: str, language: str = "en", score_threshold: float = 0.5) -> PIIDetectionResult:
        if not text or not text.strip():
            return PIIDetectionResult(False, [], 0.0, text, [], 0)
        if not self._available:
            return PIIDetectionResult(False, [], 0.0, text, [], len(text))
        with governance_span("pii-detection", "EU_AI_ACT"):
            try:
                results = self.analyzer.analyze(text=text, language=language,
                                                entities=MONITORED_ENTITIES, score_threshold=score_threshold)
                if not results:
                    return PIIDetectionResult(False, [], 0.0, text, [], len(text))
                entities = list({r.entity_type for r in results})
                risk = 0.0
                for r in results:
                    if r.entity_type in HIGH_SENS: risk += 0.4 * r.score
                    elif r.entity_type in MED_SENS: risk += 0.2 * r.score
                    else: risk += 0.1 * r.score
                risk = min(1.0, risk)
                details = [{"entity_type": r.entity_type, "start": r.start, "end": r.end, "score": round(r.score,3)} for r in results]
                anon = self._anonymize(text, results)
                record_pii_detection(entities, len(results))
                return PIIDetectionResult(True, entities, round(risk, 3), anon, details, len(text))
            except Exception as e:
                logger.error("pii_detector.error", error=str(e))
                return PIIDetectionResult(False, [], 0.0, text, [], len(text))

    def _anonymize(self, text: str, results) -> str:
        try:
            from presidio_anonymizer.entities import OperatorConfig
            ops = {e: OperatorConfig("replace", {"new_value": f"[{e}]"}) for e in MONITORED_ENTITIES}
            return self.anonymizer.anonymize(text=text, analyzer_results=results, operators=ops).text
        except Exception:
            return "[REDACTED]"

    def is_safe_for_output(self, text: str, threshold: float = 0.7) -> bool:
        r = self.detect(text)
        return not r.has_pii or r.risk_score < threshold

pii_detector = PIIDetector()
