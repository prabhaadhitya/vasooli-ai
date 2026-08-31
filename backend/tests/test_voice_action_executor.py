from datetime import datetime

from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.models.agent_action import AgentAction
from app.models.case import Case, FailureType
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.models.voice_context import RecoveryContext
from app.models.payment_status import PaymentStatus


class FakeRazorpayClient:

    def create_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return {
            "id": "plink_VOICE_TEST",
            "short_url": "https://rzp.io/voice-test",
        }

    def create_or_get_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return self.create_payment_link(
            amount=amount,
            reference_id=reference_id,
            description=description,
        )

class FakePaymentStatusRazorpayClient:

    def fetch_payment_link(
        self,
        payment_link_id,
    ):
        assert payment_link_id == "plink_STATUS_TEST"

        return {
            "id": "plink_STATUS_TEST",
            "status": "paid",
            "amount": 500000,
        }

class FailingPaymentStatusRazorpayClient:

    def fetch_payment_link(
        self,
        payment_link_id,
    ):
        raise RuntimeError(
            "Razorpay temporarily unavailable"
        )


class FailingPaymentLinkRazorpayClient:

    def create_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        raise RuntimeError(
            "Razorpay temporarily unavailable"
        )

def create_case(amount=5000):

    return Case(
        case_id="CASE-VOICE-TEST",
        source="synthetic",
        amount=amount,
        customer_reference="CUSTOMER-VOICE",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def create_executor():

    execution_agent = ExecutionAgent(
        FakeRazorpayClient()
    )

    guardrail_agent = GuardrailAgent()

    return VoiceActionExecutor(
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
    )


def test_create_payment_link_requires_consent():

    executor = create_executor()

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=False,
    )

    assert result is not None
    assert result.status == "consent_required"
    assert result.payment_url is None


def test_create_payment_link_executes_with_consent():

    executor = create_executor()

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
    )

    assert result is not None
    assert result.status == "executed"
    assert result.payment_url == (
        "https://rzp.io/voice-test"
    )


def test_high_value_payment_link_requires_human_review():

    executor = create_executor()

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(amount=15000),
        customer_consented=True,
    )

    assert result is not None
    assert result.status == "human_review_required"
    assert result.payment_url is None


def test_record_commitment_does_not_execute_external_action():

    executor = create_executor()

    result = executor.execute(
        action=AgentAction.RECORD_PAYMENT_COMMITMENT,
        case=create_case(),
        customer_consented=True,
    )

    assert result is None


def test_unknown_conversation_action_does_not_execute():

    executor = create_executor()

    result = executor.execute(
        action=AgentAction.NONE,
        case=create_case(),
        customer_consented=True,
    )

    assert result is None

def test_successful_payment_link_is_saved_to_context():

    executor = create_executor()

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
        context=context,
    )

    assert result is not None
    assert result.status == "executed"

    assert context.payment_link == (
        "https://rzp.io/voice-test"
    )

    assert context.payment_link_id == (
        "plink_VOICE_TEST"
    )

def test_failed_execution_does_not_update_context():

    executor = create_executor()

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=15000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(amount=15000),
        customer_consented=True,
        context=context,
    )

    assert result is not None
    assert result.status == "human_review_required"

    assert context.payment_link is None
    assert context.payment_link_id is None

def test_check_payment_status_returns_paid():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FakePaymentStatusRazorpayClient()
        ),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        payment_link=(
            "https://rzp.io/status-test"
        ),
        payment_link_id="plink_STATUS_TEST",
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == PaymentStatus.PAID
    assert result.payment_link_id == (
        "plink_STATUS_TEST"
    )

    assert result.amount == 5000

def test_check_payment_status_without_payment_link():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FakePaymentStatusRazorpayClient()
        ),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == PaymentStatus.NOT_FOUND

def test_check_payment_status_without_provider():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        payment_link_id="plink_STATUS_TEST",
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == PaymentStatus.NOT_FOUND

def test_check_payment_status_provider_failure_is_safe():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FailingPaymentStatusRazorpayClient()
        ),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        payment_link=(
            "https://rzp.io/status-test"
        ),
        payment_link_id="plink_STATUS_TEST",
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == PaymentStatus.NOT_FOUND

    assert result.payment_link_id == (
        "plink_STATUS_TEST"
    )

    assert "could not be verified" in (
        result.message
    ).lower()


def test_payment_link_provider_failure_is_safe():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FailingPaymentLinkRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
        context=context,
    )

    assert result is not None

    assert result.status == "failed"

    assert result.payment_url is None

    assert context.payment_link is None

    assert context.payment_link_id is None