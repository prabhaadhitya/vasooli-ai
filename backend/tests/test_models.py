from datetime import datetime

from app.models.case import Case, FailureType
from app.models.voice_context import RecoveryContext
from app.models.diagnosis import DiagnosisResult
from app.models.routing import RecoveryAction, RoutingDecision


def test_case_model():
    case = Case(
        case_id="CASE-001",
        source="synthetic",
        amount=5000,
        customer_reference="CUSTOMER-001",
        timestamp=datetime.now(),
    )

    assert case.amount == 5000
    assert case.retry_history.count == 0


def test_diagnosis_model():
    diagnosis = DiagnosisResult(
        case_id="CASE-001",
        failure_type=FailureType.SOFT_DECLINE,
        urgency_score=70,
        value_score=50,
        reasoning="Temporary payment failure detected.",
    )

    assert diagnosis.failure_type == FailureType.SOFT_DECLINE


def test_routing_model():
    routing = RoutingDecision(
        case_id="CASE-001",
        failure_type=FailureType.SOFT_DECLINE,
        action=RecoveryAction.AUTO_RETRY,
        rule_triggered="soft_decline_within_retry_limit",
        reason="Eligible for automatic retry.",
    )

    assert routing.action == RecoveryAction.AUTO_RETRY

def test_recovery_context_stores_payment_link_details():

    context = RecoveryContext(
        case_id="CASE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        payment_link="https://rzp.io/test123",
        payment_link_id="plink_TEST123",
    )

    assert context.payment_link == (
        "https://rzp.io/test123"
    )

    assert context.payment_link_id == (
        "plink_TEST123"
    )