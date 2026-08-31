from datetime import datetime

from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage

from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.models.case import Case, FailureType
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.voice_context import RecoveryContext
from app.providers.factory import create_stt_provider
from app.providers.intent_factory import create_intent_classifier
from app.providers.tts_factory import create_tts_provider
from app.providers.voice_factory import create_voice_llm
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.services.voice_pipeline import VoicePipeline
from app.services.razorpay_client import RazorpayClient


PAYMENT_LINK_ID = "plink_TVBBjvK8lp5qHq"
PAYMENT_LINK_URL = "https://rzp.io/rzp/6vKusED"


def main():

    # --------------------------------------------------
    # Providers
    # --------------------------------------------------

    stt = create_stt_provider()
    llm = create_voice_llm()
    tts = create_tts_provider()

    intent_classifier = (
        create_intent_classifier()
    )

    # --------------------------------------------------
    # Audit
    # --------------------------------------------------
    audit_storage = AuditStorage(
        "vasooli_audit.db"
    )
    audit_logger = AuditLogger(
        audit_storage
    )
    
    # --------------------------------------------------
    # Razorpay
    # --------------------------------------------------

    razorpay_client = RazorpayClient()

    guardrail_agent = GuardrailAgent()

    execution_agent = ExecutionAgent(
        razorpay_client=razorpay_client,
        guardrails=guardrail_agent,
    )

    action_executor = VoiceActionExecutor(
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        razorpay_client=razorpay_client,
    )

    # --------------------------------------------------
    # Conversation orchestrator
    # --------------------------------------------------

    orchestrator = ConversationOrchestrator(
        intent_classifier=intent_classifier,
        llm=llm,
        action_executor=action_executor,
        audit_logger=audit_logger,
    )

    # --------------------------------------------------
    # Full voice pipeline
    # --------------------------------------------------

    pipeline = VoicePipeline(
        stt=stt,
        tts=tts,
        orchestrator=orchestrator,
    )

    # --------------------------------------------------
    # Recovery case
    # --------------------------------------------------

    case = Case(
        case_id="CASE-VOICE-LINK-001",
        source="voice_test",
        amount=100,
        customer_reference="CUSTOMER-VOICE-001",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )

    context = RecoveryContext(
        case_id=case.case_id,
        customer_name="Raj Kumar",
        amount=case.amount,
        failure_type=case.failure_type.value,
        urgency_score=60,
        value_score=50,
        retry_count=0,
        recovery_status="pending",
        payment_link=PAYMENT_LINK_URL,
        payment_link_id=PAYMENT_LINK_ID,
    )

    session = ConversationSession(
        session_id="SESSION-VOICE-PAYMENT-STATUS-001",
        case_id=case.case_id,
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    # --------------------------------------------------
    # Process customer audio
    # --------------------------------------------------

    result = pipeline.process(
        input_audio=(
            "audio/test_payment_already_made.mp3"
        ),
        output_audio=(
            "audio/output/"
            "test_voice_payment_status.mp3"
        ),
        context=context,
        session=session,
        case=case,
        customer_consented=False,
    )

    # --------------------------------------------------
    # Display result
    # --------------------------------------------------

    print(
        "\n=== VASOOLI FULL VOICE "
        "PAYMENT STATUS ==="
    )

    print(
        f"Case:       {result['case_id']}"
    )

    print(
        f"Customer:   {result['transcript']}"
    )

    print(
        f"Status:     {result['status']}"
    )

    # --------------------------------------------------
    # Conversation result
    # --------------------------------------------------

    if result["intent"] is not None:

        print(
            f"Intent:     "
            f"{result['intent'].intent.value}"
        )

        print(
            f"Confidence: "
            f"{result['intent'].confidence}"
        )

    else:

        print(
            "Intent:     unavailable"
        )

    # --------------------------------------------------
    # Conversation state
    # --------------------------------------------------

    if result["state"] is not None:

        state = result["state"]

        if hasattr(state, "value"):
            state = state.value

        print(
            f"State:      {state}"
        )

    # --------------------------------------------------
    # Agent action
    # --------------------------------------------------

    if result["action"] is not None:

        action = result["action"]

        if hasattr(action, "value"):
            action = action.value

        print(
            f"Action:     {action}"
        )

    # --------------------------------------------------
    # External execution result
    # --------------------------------------------------

    execution = result["execution_result"]

    if execution is not None:

        status = getattr(
            execution,
            "status",
            None,
        )

        if hasattr(status, "value"):
            status = status.value

        if status is not None:
            print(
                f"Payment Status: {status}"
            )

        payment_link_id = getattr(
            execution,
            "payment_link_id",
            None,
        )

        if payment_link_id:
            print(
                f"Link ID:    "
                f"{payment_link_id}"
            )

        amount = getattr(
            execution,
            "amount",
            None,
        )

        if amount is not None:
            print(
                f"Amount:     "
                f"₹{amount:.2f}"
            )

        message = getattr(
            execution,
            "message",
            None,
        )

        if message:
            print(
                f"Message:    "
                f"{message}"
            )

    # --------------------------------------------------
    # Agent response
    # --------------------------------------------------

    if result["response_text"] is not None:

        print(
            f"Agent:      "
            f"{result['response_text']}"
        )

    # --------------------------------------------------
    # Audio
    # --------------------------------------------------

    if result["audio_path"] is not None:

        print(
            f"Audio:      "
            f"{result['audio_path']}"
        )

    # --------------------------------------------------
    # Development diagnostic
    # --------------------------------------------------

    if result.get("debug_error"):

        print(
            f"Debug Error: "
            f"{result['debug_error']}"
        )


if __name__ == "__main__":
    main()