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


# ======================================================
# Fake intent classifiers
# ======================================================


class FakeIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.CONFIRMS_PAYMENT,
            confidence=0.98,
            reasoning="Customer agrees to pay now.",
        )


class FakePaymentLinkIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.WANTS_PAYMENT_LINK,
            confidence=0.99,
            reasoning="Customer asks for a payment link.",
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


class FakeDisputeIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.DISPUTES_PAYMENT,
            confidence=0.99,
            reasoning=(
                "Customer disputes the payment."
            ),
        )


class FakeDeclineIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=CustomerIntent.DECLINES,
            confidence=0.99,
            reasoning=(
                "Customer declines further contact."
            ),
        )


class FakeDisputeThenPaymentLinkIntentClassifier:

    def __init__(self):
        self.calls = 0

    def classify(self, customer_message):

        self.calls += 1

        if self.calls == 1:

            return IntentResult(
                intent=CustomerIntent.DISPUTES_PAYMENT,
                confidence=0.99,
                reasoning=(
                    "Customer disputes the payment."
                ),
            )

        return IntentResult(
            intent=CustomerIntent.WANTS_PAYMENT_LINK,
            confidence=0.99,
            reasoning=(
                "Customer asks for a payment link."
            ),
        )


class FakeDeclineThenPaymentLinkIntentClassifier:

    def __init__(self):
        self.calls = 0

    def classify(self, customer_message):

        self.calls += 1

        if self.calls == 1:

            return IntentResult(
                intent=CustomerIntent.DECLINES,
                confidence=0.99,
                reasoning=(
                    "Customer declines further contact."
                ),
            )

        return IntentResult(
            intent=CustomerIntent.WANTS_PAYMENT_LINK,
            confidence=0.99,
            reasoning=(
                "Customer asks for a payment link."
            ),
        )


# ======================================================
# Fake LLMs
# ======================================================


class FakeVoiceLLM:

    def generate(self, prompt):

        assert "confirms_payment" in prompt
        assert "payment_commitment" in prompt
        assert "record_payment_commitment" in prompt

        return (
            "Bilkul ji, thank you. "
            "Payment complete kar dijiye."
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


class FakeConversationLLM:

    """
    Neutral LLM used by guardrail regression tests.

    These tests verify state/action blocking, not
    response-prompt contents.
    """

    def generate(self, prompt):

        return (
            "Ji, main aapki request samajh gaya."
        )


# ======================================================
# Fake external providers
# ======================================================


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

        assert payment_link_id == (
            "plink_STATUS_TEST"
        )

        return {
            "id": "plink_STATUS_TEST",
            "status": "paid",
            "amount": 500000,
        }


# ======================================================
# Fake audit logger
# ======================================================


class FailingAuditLogger:

    def log_conversation(
        self,
        **kwargs,
    ):

        raise RuntimeError(
            "Audit database unavailable"
        )


# ======================================================
# Test helpers
# ======================================================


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


# ======================================================
# Existing conversation tests
# ======================================================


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

    assert (
        result["execution_result"].status.value
        == "paid"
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


# ======================================================
# FR-49: Session-level dispute persistence
# ======================================================


def test_dispute_blocks_session_recovery():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakeDisputeIntentClassifier()
        ),
        llm=FakeConversationLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-DISPUTE",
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
            "I don't recognize this payment."
        ),
    )

    assert session.state == (
        ConversationState.DISPUTED
    )

    assert result["state"] == (
        ConversationState.DISPUTED
    )

    assert (
        result["customer_guardrail"].allowed
        is False
    )

    assert (
        result["customer_guardrail"]
        .requires_human_review
        is True
    )

    assert result["action"] == (
        AgentAction.ESCALATE_TO_HUMAN
    )

    assert result["execution_result"] is None


def test_disputed_session_cannot_reopen_recovery():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakeDisputeThenPaymentLinkIntentClassifier()
        ),
        llm=FakeConversationLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-DISPUTE-REOPEN",
        case_id="CASE-TEST",
        state=(
            ConversationState.DISCUSSING_PAYMENT
        ),
    )

    context = create_context()

    case = create_case()

    # --------------------------------------------------
    # Turn 1: Customer disputes the payment.
    # --------------------------------------------------

    first_result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "I don't recognize this payment."
        ),
        case=case,
    )

    assert first_result["state"] == (
        ConversationState.DISPUTED
    )

    assert (
        first_result["customer_guardrail"].allowed
        is False
    )

    # --------------------------------------------------
    # Turn 2: Customer tries to request a
    # payment link after disputing.
    # --------------------------------------------------

    second_result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Okay, send me the payment link."
        ),
        case=case,
        customer_consented=True,
    )

    # The original DISPUTED state must survive.
    assert second_result["state"] == (
        ConversationState.DISPUTED
    )

    assert session.state == (
        ConversationState.DISPUTED
    )

    # No new recovery action is allowed.
    assert second_result["action"] == (
        AgentAction.NONE
    )

    # Most importantly: no payment link is created.
    assert (
        second_result["execution_result"]
        is None
    )

    assert (
        second_result["customer_guardrail"]
        .allowed
        is False
    )

    assert (
        "previously disputed"
        in second_result[
            "customer_guardrail"
        ].reason
    )


# ======================================================
# FR-49: Session-level decline persistence
# ======================================================


def test_decline_blocks_session_recovery():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakeDeclineIntentClassifier()
        ),
        llm=FakeConversationLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-DECLINED",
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
            "No, I don't want to continue."
        ),
    )

    assert session.state == (
        ConversationState.DECLINED
    )

    assert result["state"] == (
        ConversationState.DECLINED
    )

    assert (
        result["customer_guardrail"].allowed
        is False
    )

    assert (
        result["customer_guardrail"]
        .requires_human_review
        is False
    )

    assert result["execution_result"] is None


def test_declined_session_cannot_reopen_recovery():

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            FakeDeclineThenPaymentLinkIntentClassifier()
        ),
        llm=FakeConversationLLM(),
    )

    session = ConversationSession(
        session_id="SESSION-DECLINED-REOPEN",
        case_id="CASE-TEST",
        state=(
            ConversationState.DISCUSSING_PAYMENT
        ),
    )

    context = create_context()

    case = create_case()

    # --------------------------------------------------
    # Turn 1: Customer declines further contact.
    # --------------------------------------------------

    first_result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "No, I don't want to continue."
        ),
        case=case,
    )

    assert first_result["state"] == (
        ConversationState.DECLINED
    )

    assert (
        first_result["customer_guardrail"].allowed
        is False
    )

    # --------------------------------------------------
    # Turn 2: Customer attempts to reopen recovery.
    # --------------------------------------------------

    second_result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=(
            "Okay, send me the payment link."
        ),
        case=case,
        customer_consented=True,
    )

    # The DECLINED state must persist.
    assert second_result["state"] == (
        ConversationState.DECLINED
    )

    assert session.state == (
        ConversationState.DECLINED
    )

    # No automated recovery action is allowed.
    assert second_result["action"] == (
        AgentAction.NONE
    )

    # No payment link/external action may execute.
    assert (
        second_result["execution_result"]
        is None
    )

    assert (
        second_result["customer_guardrail"]
        .allowed
        is False
    )

    assert (
        "previously declined"
        in second_result[
            "customer_guardrail"
        ].reason
    )

def test_payment_verification_not_found_reverts_to_pending():
    from app.models.payment_status import PaymentStatus, PaymentStatusResult
    from app.orchestration.recovery_lifecycle import RecoveryLifecycleState

    context = RecoveryContext(
        case_id="CASE-NOTFOUND",
        customer_name="Test",
        amount=1000,
        currency="INR",
        failure_type="hard_decline",
        urgency_score=50,
        value_score=50,
        retry_count=0,
        recovery_lifecycle_state=RecoveryLifecycleState.PAYMENT_PENDING
    )
    
    class DummyLLM:
        def generate(self, prompt: str) -> str:
            return ""
            
    orchestrator = ConversationOrchestrator(
        intent_classifier=FakeIntentClassifier(),
        llm=DummyLLM(),
        action_executor=None
    )
    
    payment_result = PaymentStatusResult(
        status=PaymentStatus.NOT_FOUND,
        payment_link_id="pl_123",
        message="Not found"
    )
    
    orchestrator._apply_payment_verification_lifecycle(
        context=context,
        payment_result=payment_result
    )
    
    assert context.recovery_lifecycle_state == RecoveryLifecycleState.PAYMENT_PENDING


def test_conversation_causation_persists_between_turns(tmp_path):
    from app.audit.storage import AuditStorage
    from app.audit.logger import AuditLogger
    
    db_path = tmp_path / "test_audit.db"
    storage = AuditStorage(str(db_path))
    logger = AuditLogger(storage)
    
    orchestrator = ConversationOrchestrator(
        intent_classifier=FakeIntentClassifier(),
        llm=FakeVoiceLLM(),
        audit_logger=logger,
    )

    session = ConversationSession(
        session_id="SESSION-REGRESSION",
        case_id="CASE-TEST",
        state=ConversationState.DISCUSSING_PAYMENT,
    )
    context = create_context()
    
    # Turn 1
    result1 = orchestrator.process_message(
        session=session,
        context=context,
        customer_message="First message",
    )
    
    assert context.audit_id is not None
    first_turn_audit_id = context.audit_id
    
    # Turn 2
    result2 = orchestrator.process_message(
        session=session,
        context=context,
        customer_message="Second message",
    )
    
    import sqlite3
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    
    assert len(rows) >= 2
    # The last row should be the audit event for the second turn
    second_row = rows[-1]
    
    assert second_row["causation_id"] == first_turn_audit_id