from datetime import datetime

from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.models.agent_action import AgentAction
from app.models.case import Case, FailureType
from app.models.payment_status import PaymentStatus
from app.models.voice_context import RecoveryContext
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)


class FakeRazorpayClient:

    def create_payment_link(
        self,
        amount,
        reference_id,
        description,
    ):
        return {
            "id": "plink_VOICE_TEST",
            "short_url": (
                "https://rzp.io/voice-test"
            ),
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
        assert (
            payment_link_id
            == "plink_STATUS_TEST"
        )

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


class FakeSMSProvider:

    def __init__(self):
        self.messages = []

    def send_sms(
        self,
        to,
        body,
    ):
        self.messages.append(
            {
                "to": to,
                "body": body,
            }
        )

        return "SM_VOICE_TEST"


class FailingSMSProvider:

    def __init__(self):
        self.messages = []

    def send_sms(
        self,
        to,
        body,
    ):
        self.messages.append(
            {
                "to": to,
                "body": body,
            }
        )

        raise RuntimeError(
            "Twilio temporarily unavailable"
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


def create_context(
    customer_phone=None,
):

    return RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        customer_phone=customer_phone,
        amount=5000,
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
    )


def create_executor(
    sms_provider=None,
):

    execution_agent = ExecutionAgent(
        FakeRazorpayClient()
    )

    guardrail_agent = GuardrailAgent()

    return VoiceActionExecutor(
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        sms_provider=sms_provider,
    )


def test_create_payment_link_requires_consent():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=False,
    )

    assert result is not None
    assert result.status == "consent_required"
    assert result.payment_url is None

    assert sms_provider.messages == []


def test_create_payment_link_executes_with_consent():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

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

    # No context/phone means no SMS attempt.
    assert sms_provider.messages == []


def test_high_value_payment_link_requires_human_review():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(amount=15000),
        customer_consented=True,
    )

    assert result is not None
    assert result.status == (
        "human_review_required"
    )
    assert result.payment_url is None

    assert sms_provider.messages == []


def test_record_commitment_does_not_execute_external_action():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    result = executor.execute(
        action=AgentAction.RECORD_PAYMENT_COMMITMENT,
        case=create_case(),
        customer_consented=True,
    )

    assert result is None
    assert sms_provider.messages == []


def test_unknown_conversation_action_does_not_execute():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    result = executor.execute(
        action=AgentAction.NONE,
        case=create_case(),
        customer_consented=True,
    )

    assert result is None
    assert sms_provider.messages == []


def test_successful_payment_link_is_saved_to_context():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    context = create_context(
        customer_phone=None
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


def test_successful_payment_link_is_sent_by_sms():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    context = create_context(
        customer_phone="+919999999999"
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
        context=context,
    )

    assert result is not None
    assert result.status == "executed"

    assert result.payment_url == (
        "https://rzp.io/voice-test"
    )

    assert len(
        sms_provider.messages
    ) == 1

    assert (
        sms_provider.messages[0]["to"]
        == "+919999999999"
    )

    assert (
        "https://rzp.io/voice-test"
        in sms_provider.messages[0]["body"]
    )

    assert (
        "Test Customer"
        in sms_provider.messages[0]["body"]
    )

    assert (
        "5,000.00"
        in sms_provider.messages[0]["body"]
    )


def test_missing_customer_phone_does_not_block_payment_link():

    sms_provider = FakeSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    context = create_context(
        customer_phone=None
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
        context=context,
    )

    assert result is not None
    assert result.status == "executed"

    assert result.payment_url == (
        "https://rzp.io/voice-test"
    )

    assert context.payment_link == (
        "https://rzp.io/voice-test"
    )

    assert sms_provider.messages == []


def test_sms_failure_does_not_invalidate_payment_link():

    sms_provider = FailingSMSProvider()

    executor = create_executor(
        sms_provider=sms_provider
    )

    context = create_context(
        customer_phone="+919999999999"
    )

    result = executor.execute(
        action=AgentAction.CREATE_PAYMENT_LINK,
        case=create_case(),
        customer_consented=True,
        context=context,
    )

    assert result is not None

    # Razorpay succeeded, therefore the recovery action
    # itself remains executed.
    assert result.status == "executed"

    assert result.payment_url == (
        "https://rzp.io/voice-test"
    )

    assert result.reference == (
        "plink_VOICE_TEST"
    )

    assert (
        "could not be delivered"
        in result.message.lower()
    )

    # The payment link remains associated with the context.
    assert context.payment_link == (
        "https://rzp.io/voice-test"
    )

    assert context.payment_link_id == (
        "plink_VOICE_TEST"
    )


def test_failed_execution_does_not_update_context():

    sms_provider = FakeSMSProvider()

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FailingPaymentLinkRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        sms_provider=sms_provider,
    )

    context = create_context(
        customer_phone="+919999999999"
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

    assert sms_provider.messages == []


def test_check_payment_status_returns_paid():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FakePaymentStatusRazorpayClient()
        ),
        sms_provider=FakeSMSProvider(),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        customer_phone="+919999999999",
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
        sms_provider=FakeSMSProvider(),
    )

    context = create_context(
        customer_phone="+919999999999"
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == (
        PaymentStatus.NOT_FOUND
    )


def test_check_payment_status_without_provider():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        sms_provider=FakeSMSProvider(),
    )

    context = create_context(
        customer_phone="+919999999999"
    )

    context.payment_link_id = (
        "plink_STATUS_TEST"
    )

    result = executor.execute(
        action=AgentAction.CHECK_PAYMENT_STATUS,
        case=create_case(),
        context=context,
    )

    assert result.status == (
        PaymentStatus.NOT_FOUND
    )


def test_check_payment_status_provider_failure_is_safe():

    executor = VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FailingPaymentStatusRazorpayClient()
        ),
        sms_provider=FakeSMSProvider(),
    )

    context = RecoveryContext(
        case_id="CASE-VOICE-TEST",
        customer_name="Test Customer",
        customer_phone="+919999999999",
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

    assert result.status == (
        PaymentStatus.NOT_FOUND
    )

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
        sms_provider=FakeSMSProvider(),
    )

    context = create_context(
        customer_phone="+919999999999"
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