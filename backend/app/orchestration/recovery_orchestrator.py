from pydantic import BaseModel

from app.agents.diagnosis import DiagnosisAgent
from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.agents.routing import RoutingAgent
from app.agents.circuit_breaker import SystemicCircuitBreaker
from app.models.case import Case
from app.models.routing import RoutingDecision
import logging
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
    transition_recovery_state,
)

logger = logging.getLogger(__name__)

class RecoveryResult(BaseModel):
    case_id: str
    lifecycle_state: RecoveryLifecycleState
    diagnosis: object
    routing_decision: RoutingDecision
    execution_result: object | None = None
    escalation_required: bool = False
    reason: str
    audit_id: int | None = None


class RecoveryOrchestrator:

    def __init__(
        self,
        diagnosis_agent: DiagnosisAgent,
        routing_agent: RoutingAgent,
        execution_agent: ExecutionAgent,
        guardrail_agent: GuardrailAgent,
        audit_logger=None,
        circuit_breaker: SystemicCircuitBreaker | None = None,
    ):
        self.diagnosis_agent = diagnosis_agent
        self.routing_agent = routing_agent
        self.execution_agent = execution_agent
        self.guardrail_agent = guardrail_agent
        self.audit_logger = audit_logger
        self.circuit_breaker = circuit_breaker

    # --------------------------------------------------
    # Lifecycle event recording
    # --------------------------------------------------

    def _record_lifecycle_event(
        self,
        case_id: str,
        from_state: RecoveryLifecycleState,
        to_state: RecoveryLifecycleState,
        event: str,
        reason: str,
    ) -> None:

        if self.audit_logger is None:
            return

        try:
            self.audit_logger.log_recovery_event(
                case_id=case_id,
                from_state=from_state,
                to_state=to_state,
                event=event,
                reason=reason,
            )
        except Exception as e:
            # Audit must never break recovery.
            logger.warning(f"Audit logging failed (non-fatal): {e}")

    # --------------------------------------------------
    # Lifecycle transition
    # --------------------------------------------------

    def _transition(
        self,
        case_id: str,
        current_state: RecoveryLifecycleState,
        event: str,
        reason: str,
    ) -> RecoveryLifecycleState:

        next_state = transition_recovery_state(
            current_state,
            event,
        )

        self._record_lifecycle_event(
            case_id=case_id,
            from_state=current_state,
            to_state=next_state,
            event=event,
            reason=reason,
        )

        return next_state

    # --------------------------------------------------
    # Process recovery case
    # --------------------------------------------------

    def process_case(
        self,
        case: Case,
    ) -> RecoveryResult:

        lifecycle_state = (
            RecoveryLifecycleState.NEW
        )

        # --------------------------------------------------
        # 1. Diagnose
        # --------------------------------------------------

        diagnosis = (
            self.diagnosis_agent.diagnose(case)
        )

        lifecycle_state = self._transition(
            case_id=case.case_id,
            current_state=lifecycle_state,
            event="diagnosis_completed",
            reason=diagnosis.reasoning,
        )

        # --------------------------------------------------
        # 1.5. Systemic Circuit Breaker
        # --------------------------------------------------

        if self.circuit_breaker is not None:
            breaker_result = self.circuit_breaker.check(case, diagnosis)
            
            if breaker_result.halted:
                lifecycle_state = self._transition(
                    case_id=case.case_id,
                    current_state=lifecycle_state,
                    event="human_escalation",
                    reason=breaker_result.reason,
                )

                from app.models.routing import RoutingDecision, RecoveryAction
                mock_routing = RoutingDecision(
                    case_id=case.case_id,
                    failure_type=diagnosis.failure_type,
                    action=RecoveryAction.AUTO_RETRY,
                    rule_triggered="systemic_circuit_breaker",
                    reason=breaker_result.reason,
                )

                return RecoveryResult(
                    case_id=case.case_id,
                    lifecycle_state=lifecycle_state,
                    diagnosis=diagnosis,
                    routing_decision=mock_routing,
                    execution_result=None,
                    escalation_required=True,
                    reason=breaker_result.reason,
                    audit_id=None,
                )

        # --------------------------------------------------
        # 2. Route
        # --------------------------------------------------

        routing_decision = (
            self.routing_agent.route(
                case,
                diagnosis,
            )
        )

        # --------------------------------------------------
        # 3. Handle routing-level human escalation
        # --------------------------------------------------

        if (
            routing_decision.rule_triggered
            == "high_value_human_review"
        ):

            lifecycle_state = self._transition(
                case_id=case.case_id,
                current_state=lifecycle_state,
                event="human_escalation",
                reason=routing_decision.reason,
            )

            routing_audit_id = self._audit_planning(
                case=case,
                diagnosis=diagnosis,
                routing_decision=routing_decision,
            )

            return RecoveryResult(
                case_id=case.case_id,
                lifecycle_state=lifecycle_state,
                diagnosis=diagnosis,
                routing_decision=routing_decision,
                execution_result=None,
                escalation_required=True,
                reason=routing_decision.reason,
                audit_id=routing_audit_id,
            )

        # --------------------------------------------------
        # 4. Recovery planned
        # --------------------------------------------------

        lifecycle_state = self._transition(
            case_id=case.case_id,
            current_state=lifecycle_state,
            event="recovery_planned",
            reason=routing_decision.reason,
        )

        # --------------------------------------------------
        # 5. Audit diagnosis + routing
        # --------------------------------------------------

        routing_audit_id = self._audit_planning(
            case=case,
            diagnosis=diagnosis,
            routing_decision=routing_decision,
        )

        # --------------------------------------------------
        # 6. Return plan
        #
        # IMPORTANT:
        # No external recovery action is executed here.
        # --------------------------------------------------

        return RecoveryResult(
            case_id=case.case_id,
            lifecycle_state=lifecycle_state,
            diagnosis=diagnosis,
            routing_decision=routing_decision,
            execution_result=None,
            escalation_required=False,
            reason=routing_decision.reason,
            audit_id=routing_audit_id,
        )

    # --------------------------------------------------
    # Audit diagnosis + routing
    # --------------------------------------------------

    def _audit_planning(
        self,
        case: Case,
        diagnosis,
        routing_decision,
    ) -> int | None:

        if self.audit_logger is None:
            return None

        try:

            diag_id = self.audit_logger.log_diagnosis(
                case_id=case.case_id,
                diagnosis_result=(
                    diagnosis.failure_type.value
                ),
                diagnosis_reasoning=(
                    diagnosis.reasoning
                ),
            )

            routing_id = self.audit_logger.log_routing(
                case_id=case.case_id,
                routing_decision=(
                    routing_decision.action.value
                ),
                routing_rule_triggered=(
                    routing_decision.rule_triggered
                ),
                causation_id=diag_id,
            )
            
            return routing_id

        except Exception as e:
            # Audit failures must never break recovery.
            logger.warning(f"Audit logging failed (non-fatal): {e}")
            return None

    # --------------------------------------------------
    # Execute recovery plan
    # --------------------------------------------------

    def execute_recovery(
        self,
        case: Case,
        recovery_result: RecoveryResult,
        customer_consented: bool = False,
    ) -> RecoveryResult:

        current_state = (
            recovery_result.lifecycle_state
        )

        # --------------------------------------------------
        # 1. Already escalated
        # --------------------------------------------------

        if (
            current_state
            == RecoveryLifecycleState.ESCALATED
        ):
            return recovery_result

        # --------------------------------------------------
        # 2. Execute selected recovery action
        # --------------------------------------------------

        execution_result = (
            self.execution_agent.execute(
                case=case,
                decision=(
                    recovery_result.routing_decision
                ),
                customer_consented=(
                    customer_consented
                ),
            )
        )

        # --------------------------------------------------
        # 3. Normalize execution status
        # --------------------------------------------------

        status = execution_result.status

        if hasattr(status, "value"):
            status = status.value

        # --------------------------------------------------
        # 4. Determine lifecycle transition
        # --------------------------------------------------

        lifecycle_event = "recovery_executed"

        # Certain outcomes require human escalation.
        if status in {
            "blocked",
            "human_review_required",
        }:

            lifecycle_event = "human_escalation"

        # Customer has not consented yet.
        #
        # For outreach actions this means the case is
        # waiting for outreach/conversation.
        elif (
            status == "consent_required"
            and recovery_result.routing_decision.action.value
            in {
                "voice_with_sms_link",
            }
        ):

            lifecycle_event = "outreach_started"

        # --------------------------------------------------
        # 5. Successful payment-link creation
        # --------------------------------------------------
        #
        # Creating a payment link does NOT mean that the
        # customer has paid.
        #
        # The correct lifecycle state is PAYMENT_PENDING.
        #
        # This transition is only valid when the execution
        # actually produced a payment link.

        elif (
            status == "executed"
            and getattr(
                execution_result,
                "payment_url",
                None,
            ) is not None
            and getattr(
                execution_result,
                "reference",
                None,
            ) is not None
        ):

            lifecycle_event = "payment_pending"

        # --------------------------------------------------
        # 6. Apply lifecycle transition
        # --------------------------------------------------

        next_state = current_state

        try:

            next_state = self._transition(
                case_id=case.case_id,
                current_state=current_state,
                event=lifecycle_event,
                reason=execution_result.message,
            )

        except ValueError:
            # Preserve current state if this action does not
            # have a valid lifecycle transition.

            next_state = current_state

        # --------------------------------------------------
        # 7. Audit action
        # --------------------------------------------------
        
        action_audit_id = None

        if self.audit_logger is not None:

            try:

                action_audit_id = self.audit_logger.log_action(
                    case_id=case.case_id,
                    action_taken=(
                        recovery_result
                        .routing_decision
                        .action
                        .value
                    ),
                    action_outcome=status,
                    causation_id=recovery_result.audit_id,
                )

            except Exception as e:
                # Audit must never break recovery.
                logger.warning(f"Audit logging failed (non-fatal): {e}")

        # --------------------------------------------------
        # 8. Return updated result
        # --------------------------------------------------

        return RecoveryResult(
            case_id=case.case_id,
            lifecycle_state=next_state,
            diagnosis=(
                recovery_result.diagnosis
            ),
            routing_decision=(
                recovery_result.routing_decision
            ),
            execution_result=execution_result,
            escalation_required=(
                next_state
                == RecoveryLifecycleState.ESCALATED
            ),
            reason=recovery_result.reason,
            audit_id=action_audit_id if action_audit_id else recovery_result.audit_id,
        )