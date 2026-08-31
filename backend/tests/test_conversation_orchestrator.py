from datetime import datetime


from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.case import Case, FailureType
from app.models.voice_context import RecoveryContext
from app.models.voice_intent import (
    CustomerIntent,
    IntentResult,
)
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.models.agent_action import AgentAction


class FakeIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.CONFIRMS_PAYMENT,
            confidence=0.98,
            reasoning="Customer agrees to pay now.",
        )


class FakeVoiceLLM:

    def generate(self, prompt):

        assert "confirms_payment" in prompt
        assert "payment_commitment" in prompt
        assert "record_payment_commitment" in prompt

        return (
            "Bilkul ji, thank you. "
            "Payment complete kar dijiye."
        )


class FakePaymentLinkIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.WANTS_PAYMENT_LINK,
            confidence=0.99,
            reasoning="Customer asks for a payment link.",
        )


class FakePaymentLinkLLM:

    def generate(self, prompt):

        assert "wants_payment_link" in prompt
        assert "payment_link_requested" in prompt
        assert "create_payment_link" in prompt
        assert "https://rzp.io/voice-test" in prompt

        return (
            "Bilkul ji, payment link "
            "aapko bhej raha hoon."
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

class FakePaymentStatusIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.PAYMENT_ALREADY_MADE,
            confidence=0.99,
            reasoning=(
                "Customer says the payment "
                "has already been made."
            ),
        )


class FakePaymentStatusLLM:

    def generate(self, prompt):

        assert "payment_already_made" in prompt
        assert "check_payment_status" in prompt
        assert "payment_status: paid" in prompt
        assert "verified_amount: 5000.0" in prompt

        return (
            "Ji, payment successfully receive "
            "ho gaya hai. Dhanyavaad!"
        )


class FakePaymentStatusRazorpayClient:

    def fetch_payment_link(
        self,
        payment_link_id,
    ):

        assert payment_link_id == (
            "plink_STATUS_TEST"
        )

        return {
            "id": "plink_STATUS_TEST",
            "status": "paid",
            "amount": 500000,
        }

class FailingAuditLogger:

    def log_conversation(
        self,
        **kwargs,
    ):
        raise RuntimeError(
            "Audit database unavailable"
        )


def create_context():

    return RecoveryContext(
        case_id="CASE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=60,
        value_score=70,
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


def create_action_executor():

    return VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
    )


def test_conversation_orchestrator():

    orchestrator = ConversationOrchestrator(
        intent_classifier=FakeIntentClassifier(),
        llm=FakeVoiceLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-001",
        case_id="CASE-TEST",
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    context = create_context()

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Haan ji, main abhi payment kar deta hoon."
        ),
    )

    assert (
        result["intent"].intent
        == CustomerIntent.CONFIRMS_PAYMENT
    )

    assert (
        result["state"]
        == ConversationState.PAYMENT_COMMITMENT
    )

    assert result["action"].value == (
        "record_payment_commitment"
    )

    assert result["execution_result"] is None

    assert result["response_text"] == (
        "Bilkul ji, thank you. "
        "Payment complete kar dijiye."
    )

    assert result["turn_count"] == 2


def test_customer_and_agent_turns_are_saved():

    orchestrator = ConversationOrchestrator(
        intent_classifier=FakeIntentClassifier(),
        llm=FakeVoiceLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-002",
        case_id="CASE-TEST",
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    context = create_context()

    orchestrator.process_message(
        session=session,
        context=context,
        customer_message="I will pay now.",
    )

    assert len(session.turns) == 2
    assert session.turns[0].role == "customer"
    assert session.turns[1].role == "agent"


def test_payment_link_action_executes():

    orchestrator = ConversationOrchestrator(
        intent_classifier=FakePaymentLinkIntentClassifier(),
        llm=FakePaymentLinkLLM(),
        action_executor=create_action_executor(),
    )

    session = ConversationSession(
        session_id="SESSION-003",
        case_id="CASE-TEST",
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    context = create_context()
    case = create_case()

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Payment link bhej dijiye."
        ),
        case=case,
        customer_consented=False,
    )

    assert result["action"].value == (
        "create_payment_link"
    )

    assert result["execution_result"] is not None

    assert (
        result["execution_result"].status
        == "executed"
    )

    assert (
        result["execution_result"].payment_url
        == "https://rzp.io/voice-test"
    )

def create_status_action_executor():

    return VoiceActionExecutor(
        execution_agent=ExecutionAgent(
            FakeRazorpayClient()
        ),
        guardrail_agent=GuardrailAgent(),
        razorpay_client=(
            FakePaymentStatusRazorpayClient()
        ),
    )

def test_payment_already_made_verifies_status():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakePaymentStatusIntentClassifier()
        ),
        llm=FakePaymentStatusLLM(),
        action_executor=(
            create_status_action_executor()
        ),
    )

    session = ConversationSession(
        session_id="SESSION-004",
        case_id="CASE-TEST",
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    context = create_context()

    context.payment_link = (
        "https://rzp.io/status-test"
    )

    context.payment_link_id = (
        "plink_STATUS_TEST"
    )

    case = create_case()

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Haan ji, maine payment kar diya hai."
        ),
        case=case,
        customer_consented=False,
    )

    assert result["intent"].intent == (
        CustomerIntent.PAYMENT_ALREADY_MADE
    )

    assert result["action"] == (
        AgentAction.CHECK_PAYMENT_STATUS
    )

    assert result["execution_result"].status.value == (
        "paid"
    )

    assert result["execution_result"].amount == (
        5000
    )

    assert result["response_text"] == (
        "Ji, payment successfully receive "
        "ho gaya hai. Dhanyavaad!"
    )

    assert result["turn_count"] == 2

def test_audit_failure_does_not_break_conversation():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakeIntentClassifier()
        ),
        llm=FakeVoiceLLM(),
        audit_logger=(
            FailingAuditLogger()
        ),
    )

    session = ConversationSession(
        session_id="SESSION-AUDIT-FAIL",
        case_id="CASE-TEST",
        state=(
            ConversationState.DISCUSSING_PAYMENT
        ),
    )

    context = create_context()

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Haan ji, main abhi payment "
            "kar deta hoon."
        ),
    )

    assert result["intent"].intent == (
        CustomerIntent.CONFIRMS_PAYMENT
    )

    assert result["action"] == (
        AgentAction.RECORD_PAYMENT_COMMITMENT
    )

    assert result["response_text"] == (
        "Bilkul ji, thank you. "
        "Payment complete kar dijiye."
    )

    assert result["turn_count"] == 2