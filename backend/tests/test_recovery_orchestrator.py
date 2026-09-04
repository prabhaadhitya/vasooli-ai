from datetime import datetime

from app.agents.diagnosis import DiagnosisAgent
from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.agents.routing import RoutingAgent
from app.models.case import Case, FailureType
from app.models.routing import RecoveryAction
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)
from app.orchestration.recovery_orchestrator import (
    RecoveryOrchestrator,
)


class FakeDiagnosisLLM:

    def generate_json(self, prompt, schema):
        return {
            "failure_type": "soft_decline",
            "urgency_score": 70,
            "value_score": 80,
            "reasoning": (
                "Temporary payment failure."
            ),
        }


class FakeRazorpayClient:

    def create_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return {
            "id": "plink_ORCHESTRATOR_TEST",
            "short_url": (
                "https://rzp.io/orchestrator-test"
            ),
        }


class FakeAuditLogger:

    def __init__(self):
        self.diagnoses = []
        self.routes = []
        self.actions = []
        self.recovery_events = []

    def log_diagnosis(
        self,
        case_id,
        diagnosis_result,
        diagnosis_reasoning,
    ):
        self.diagnoses.append(
            {
                "case_id": case_id,
                "diagnosis_result": diagnosis_result,
                "diagnosis_reasoning": (
                    diagnosis_reasoning
                ),
            }
        )
        return 1

    def log_routing(
        self,
        case_id,
        routing_decision,
        routing_rule_triggered,
        causation_id=None,
    ):
        self.routes.append(
            {
                "case_id": case_id,
                "routing_decision": (
                    routing_decision
                ),
                "routing_rule_triggered": (
                    routing_rule_triggered
                ),
                "causation_id": causation_id,
            }
        )
        return 2

    def log_action(
        self,
        case_id,
        action_taken,
        action_outcome,
        causation_id=None,
    ):
        self.actions.append(
            {
                "case_id": case_id,
                "action_taken": action_taken,
                "action_outcome": action_outcome,
                "causation_id": causation_id,
            }
        )
        return 3

    def log_recovery_event(
        self,
        case_id,
        from_state,
        to_state,
        event,
        reason,
    ):
        self.recovery_events.append(
            {
                "case_id": case_id,
                "from_state": from_state.value,
                "to_state": to_state.value,
                "event": event,
                "reason": reason,
            }
        )


def create_case(amount=5000):

    return Case(
        case_id="CASE-ORCH-001",
        source="synthetic",
        amount=amount,
        customer_reference="CUSTOMER-001",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def create_orchestrator(
    audit_logger=None,
):

    diagnosis_agent = DiagnosisAgent(
        FakeDiagnosisLLM()
    )

    guardrail_agent = GuardrailAgent()

    routing_agent = RoutingAgent(
        guardrails=guardrail_agent
    )

    execution_agent = ExecutionAgent(
        FakeRazorpayClient()
    )

    return RecoveryOrchestrator(
        diagnosis_agent=diagnosis_agent,
        routing_agent=routing_agent,
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        audit_logger=audit_logger,
    )


def test_new_case_is_diagnosed_and_routed():

    orchestrator = create_orchestrator()

    result = orchestrator.process_case(
        create_case()
    )

    assert result.case_id == "CASE-ORCH-001"

    assert result.diagnosis is not None

    assert (
        result.lifecycle_state
        == RecoveryLifecycleState.RECOVERY_PLANNED
    )

    assert (
        result.routing_decision.action
        == RecoveryAction.AUTO_RETRY
    )

    assert result.execution_result is None


def test_soft_decline_executes_auto_retry():

    orchestrator = create_orchestrator()

    planned = orchestrator.process_case(
        create_case()
    )

    result = orchestrator.execute_recovery(
        case=create_case(),
        recovery_result=planned,
    )

    assert result.execution_result is not None

    assert (
        result.execution_result.status
        == "simulated"
    )

    assert (
        result.execution_result.reference
        == "RETRY-CASE-ORCH-001"
    )

    assert (
        result.lifecycle_state
        == RecoveryLifecycleState.PAYMENT_PENDING
    )


def test_payment_link_strategy_executes():

    class PaymentLinkRoutingAgent:

        def route(self, case, diagnosis):

            from app.models.routing import (
                RoutingDecision,
            )

            return RoutingDecision(
                case_id=case.case_id,
                failure_type=diagnosis.failure_type,
                action=(
                    RecoveryAction.VOICE_WITH_SMS_LINK
                ),
                rule_triggered="test_payment_link",
                reason=(
                    "Test payment-link strategy."
                ),
            )

    diagnosis_agent = DiagnosisAgent(
        FakeDiagnosisLLM()
    )

    guardrail_agent = GuardrailAgent()

    execution_agent = ExecutionAgent(
        FakeRazorpayClient()
    )

    orchestrator = RecoveryOrchestrator(
        diagnosis_agent=diagnosis_agent,
        routing_agent=PaymentLinkRoutingAgent(),
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
    )

    planned = orchestrator.process_case(
        create_case()
    )

    result = orchestrator.execute_recovery(
        case=create_case(),
        recovery_result=planned,
    )

    assert result.execution_result is not None

    assert (
        result.execution_result.status
        == "consent_required"
    )

    assert (
        result.lifecycle_state
        == RecoveryLifecycleState.OUTREACH_PENDING
    )


def test_high_value_case_requires_human_review():

    orchestrator = create_orchestrator()

    result = orchestrator.process_case(
        create_case(amount=15000)
    )

    assert (
        result.lifecycle_state
        == RecoveryLifecycleState.ESCALATED
    )

    assert result.escalation_required is True

    assert result.execution_result is None


def test_audit_is_recorded():

    audit_logger = FakeAuditLogger()

    orchestrator = create_orchestrator(
        audit_logger=audit_logger
    )

    planned = orchestrator.process_case(
        create_case()
    )

    assert len(audit_logger.diagnoses) == 1
    assert len(audit_logger.routes) == 1
    assert len(audit_logger.actions) == 0

    orchestrator.execute_recovery(
        case=create_case(),
        recovery_result=planned,
    )

    assert len(audit_logger.actions) == 1

    assert (
        audit_logger.actions[0]["action_taken"]
        == "auto_retry"
    )

    assert (
        audit_logger.actions[0]["action_outcome"]
        == "simulated"
    )


def test_orchestrator_does_not_mark_payment_as_recovered():

    orchestrator = create_orchestrator()

    planned = orchestrator.process_case(
        create_case()
    )

    result = orchestrator.execute_recovery(
        case=create_case(),
        recovery_result=planned,
    )

    assert (
        result.lifecycle_state
        != RecoveryLifecycleState.RECOVERED
    )


def test_result_contains_reason():

    orchestrator = create_orchestrator()

    result = orchestrator.process_case(
        create_case()
    )

    assert result.reason


def test_process_case_records_lifecycle_events():

    audit_logger = FakeAuditLogger()

    orchestrator = create_orchestrator(
        audit_logger=audit_logger
    )

    result = orchestrator.process_case(
        create_case()
    )

    events = audit_logger.recovery_events

    assert len(events) == 2

    assert (
        events[0]["from_state"]
        == "new"
    )

    assert (
        events[0]["to_state"]
        == "diagnosed"
    )

    assert (
        events[0]["event"]
        == "diagnosis_completed"
    )

    assert (
        events[1]["from_state"]
        == "diagnosed"
    )

    assert (
        events[1]["to_state"]
        == "recovery_planned"
    )

    assert (
        events[1]["event"]
        == "recovery_planned"
    )


def test_execute_recovery_records_lifecycle_event():

    audit_logger = FakeAuditLogger()

    orchestrator = create_orchestrator(
        audit_logger=audit_logger
    )

    planned = orchestrator.process_case(
        create_case()
    )

    orchestrator.execute_recovery(
        case=create_case(),
        recovery_result=planned,
    )

    events = audit_logger.recovery_events

    assert len(events) == 3

    assert (
        events[-1]["from_state"]
        == "recovery_planned"
    )

    assert (
        events[-1]["to_state"]
        == "payment_pending"
    )

    assert (
        events[-1]["event"]
        == "recovery_executed"
    )