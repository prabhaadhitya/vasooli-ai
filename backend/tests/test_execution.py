from datetime import datetime

from app.agents.execution import ExecutionAgent
from app.models.case import Case, FailureType
from app.models.routing import (
    RecoveryAction,
    RoutingDecision,
)


class FakeRazorpayClient:
    def create_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return {
            "id": "plink_TEST123",
            "short_url": "https://rzp.io/test123",
        }

    def create_or_get_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return self.create_payment_link(
            amount,
            reference_id,
            description,
        )


def create_case():
    return Case(
        case_id="CASE-TEST",
        source="synthetic",
        amount=5000,
        customer_reference="CUSTOMER-TEST",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def create_decision(action):
    return RoutingDecision(
        case_id="CASE-TEST",
        failure_type=FailureType.SOFT_DECLINE,
        action=action,
        rule_triggered="test_rule",
        reason="Test decision.",
    )


def test_auto_retry_is_simulated():
    agent = ExecutionAgent(FakeRazorpayClient())

    result = agent.execute(
        create_case(),
        create_decision(RecoveryAction.AUTO_RETRY),
    )

    assert result.status == "simulated"
    assert result.reference == "RETRY-CASE-TEST"


def test_voice_with_sms_link_requires_consent():
    agent = ExecutionAgent(FakeRazorpayClient())

    result = agent.execute(
        create_case(),
        create_decision(
            RecoveryAction.VOICE_WITH_SMS_LINK
        ),
        customer_consented=False,
    )

    assert result.status == "consent_required"
    assert result.payment_url is None


def test_consented_voice_with_sms_link_creates_payment_link():
    agent = ExecutionAgent(FakeRazorpayClient())

    result = agent.execute(
        create_case(),
        create_decision(
            RecoveryAction.VOICE_WITH_SMS_LINK
        ),
        customer_consented=True,
    )

    assert result.status == "executed"
    assert result.reference == "plink_TEST123"
    assert result.payment_url == "https://rzp.io/test123"