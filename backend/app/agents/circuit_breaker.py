from dataclasses import dataclass

from app.audit.logger import AuditLogger
from app.config import settings
from app.models.case import Case


@dataclass
class CircuitBreakerResult:
    halted: bool
    reason: str


class SystemicCircuitBreaker:
    def __init__(self, audit_logger: AuditLogger | None = None):
        self.audit_logger = audit_logger

    def check(self, case: Case, diagnosis) -> CircuitBreakerResult:
        if self.audit_logger is None:
            return CircuitBreakerResult(halted=False, reason="")

        failure_type = diagnosis.failure_type
        if hasattr(failure_type, "value"):
            failure_type = failure_type.value

        threshold = settings.circuit_breaker_threshold
        window = settings.circuit_breaker_window_minutes

        try:
            historical_count = self.audit_logger.get_recent_diagnosis_count(
                failure_type=failure_type,
                window_minutes=window,
            )
        except Exception:
            # If the audit log query fails, fail-safe escalate because safety monitor is blind
            return CircuitBreakerResult(
                halted=True, 
                reason="systemic_circuit_breaker_unavailable"
            )

        # The current case is not yet persisted in the audit log during this check.
        # Therefore, we calculate (historical_count + 1) to determine if the threshold is breached.
        if historical_count + 1 >= threshold:
            return CircuitBreakerResult(
                halted=True,
                reason="systemic_circuit_breaker_halt",
            )

        return CircuitBreakerResult(halted=False, reason="")
