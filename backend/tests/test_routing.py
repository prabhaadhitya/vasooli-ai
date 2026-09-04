from datetime import datetime

from app.agents.guardrails import GuardrailAgent
from app.agents.routing import RoutingAgent
from app.models.case import Case, FailureType, RetryRecord
from app.models.diagnosis import DiagnosisResult
from app.models.routing import RecoveryAction


def create_case(
    amount=5000,
    retry_count=0,
):
    return Case(
        case_id="CASE-TEST",
        source="synthetic",
        amount=amount,
        customer_reference="CUSTOMER-TEST",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
        retry_history=RetryRecord(
            count=retry_count,
        ),
    )


def create_diagnosis(failure_type):
    return DiagnosisResult(
        case_id="CASE-TEST",
        failure_type=failure_type,
        urgency_score=60,
        value_score=70,
        reasoning="Test diagnosis.",
    )


def test_soft_decline_routes_to_auto_retry():
    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=3000)
    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert result.action == RecoveryAction.AUTO_RETRY
    assert (
        result.rule_triggered
        == "soft_decline_auto_retry"
    )


def test_repeated_failure_routes_to_voice_with_sms_link():
    agent = RoutingAgent(GuardrailAgent())

    case = create_case(
        amount=3000,
        retry_count=2,
    )

    diagnosis = create_diagnosis(
        FailureType.HARD_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


def test_normal_case_routes_to_voice_with_sms_link():
    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=2000)

    diagnosis = create_diagnosis(
        FailureType.CHECKOUT_ABANDONMENT
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )

    assert (
        result.rule_triggered
        == "default_voice_with_sms_link"
    )


def test_retry_limit_prevents_auto_retry():
    agent = RoutingAgent(GuardrailAgent())

    case = create_case(
        amount=3000,
        retry_count=3,
    )

    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )

    assert (
        result.rule_triggered
        == "retry_limit_reached"
    )


def test_high_value_case_requires_review():
    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=15000)

    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.rule_triggered
        == "high_value_human_review"
    )

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


# --------------------------------------------------
# SRS v4 regression tests
# --------------------------------------------------


def test_srs_v4_soft_decline_first_time_auto_retry():
    """SRS v4: soft_decline + retry_count=0 -> auto_retry."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(
        amount=3000,
        retry_count=0,
    )

    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action == RecoveryAction.AUTO_RETRY
    )

    assert (
        result.rule_triggered
        == "soft_decline_auto_retry"
    )


def test_srs_v4_soft_decline_one_retry_escalates():
    """SRS v4: soft_decline + retry_count=1 -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(
        amount=3000,
        retry_count=1,
    )

    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )

    assert (
        result.rule_triggered
        == "soft_decline_previous_retry"
    )


def test_srs_v4_soft_decline_two_retries_escalates():
    """SRS v4: soft_decline + retry_count=2 -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(
        amount=3000,
        retry_count=2,
    )

    diagnosis = create_diagnosis(
        FailureType.SOFT_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


def test_srs_v4_hard_decline_routes_to_voice():
    """SRS v4: hard_decline -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=3000)

    diagnosis = create_diagnosis(
        FailureType.HARD_DECLINE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )

    assert (
        result.rule_triggered
        == "default_voice_with_sms_link"
    )


def test_srs_v4_checkout_abandonment_routes_to_voice():
    """SRS v4: checkout_abandonment -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=3000)

    diagnosis = create_diagnosis(
        FailureType.CHECKOUT_ABANDONMENT
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


def test_srs_v4_mandate_failure_routes_to_voice():
    """SRS v4: mandate_failure -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=3000)

    diagnosis = create_diagnosis(
        FailureType.MANDATE_FAILURE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


def test_srs_v4_overdue_receivable_routes_to_voice():
    """SRS v4: overdue_receivable -> voice_with_sms_link."""

    agent = RoutingAgent(GuardrailAgent())

    case = create_case(amount=3000)

    diagnosis = create_diagnosis(
        FailureType.OVERDUE_RECEIVABLE
    )

    result = agent.route(case, diagnosis)

    assert (
        result.action
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )