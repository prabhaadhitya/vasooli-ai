from datetime import datetime, timedelta

from app.agents.guardrails import GuardrailAgent
from app.models.case import Case, FailureType, RetryRecord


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


def test_retry_limit_allows_case_below_limit():
    agent = GuardrailAgent()
    case = create_case(retry_count=2)

    result = agent.check_retry_limit(case)

    assert result.allowed is True
    assert result.requires_human_review is False


def test_retry_limit_blocks_case_at_limit():
    agent = GuardrailAgent()
    case = create_case(retry_count=3)

    result = agent.check_retry_limit(case)

    assert result.allowed is False


def test_high_value_case_requires_human_review():
    agent = GuardrailAgent()
    case = create_case(amount=15000)

    result = agent.check_amount_threshold(case)

    assert result.allowed is False
    assert result.requires_human_review is True


def test_normal_amount_is_allowed():
    agent = GuardrailAgent()
    case = create_case(amount=5000)

    result = agent.check_amount_threshold(case)

    assert result.allowed is True
    assert result.requires_human_review is False


def test_active_cooldown_blocks_contact():
    agent = GuardrailAgent()
    case = create_case()

    last_contact = datetime.now() - timedelta(minutes=30)

    result = agent.check_cooldown(
        case,
        last_contact_at=last_contact,
    )

    assert result.allowed is False


def test_expired_cooldown_allows_contact():
    agent = GuardrailAgent()
    case = create_case()

    last_contact = datetime.now() - timedelta(minutes=120)

    result = agent.check_cooldown(
        case,
        last_contact_at=last_contact,
    )

    assert result.allowed is True


def test_customer_dispute_stops_action():
    agent = GuardrailAgent()

    result = agent.check_customer_response(
        disputed=True
    )

    assert result.allowed is False
    assert result.requires_human_review is True


def test_customer_decline_stops_contact():
    agent = GuardrailAgent()

    result = agent.check_customer_response(
        declined_contact=True
    )

    assert result.allowed is False