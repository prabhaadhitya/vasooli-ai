from datetime import datetime

from app.models.case import Case, FailureType
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.voice_context import RecoveryContext
from app.providers.factory import create_stt_provider
from app.providers.voice_factory import create_voice_llm
from app.providers.tts_factory import create_tts_provider
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.razorpay_client import RazorpayClient
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.providers.intent_factory import (
    create_intent_classifier,
)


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
    # External services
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
    )

    # --------------------------------------------------
    # Voice pipeline
    # --------------------------------------------------

    from app.services.voice_pipeline import (
        VoicePipeline,
    )

    pipeline = VoicePipeline(
        stt=stt,
        tts=tts,
        orchestrator=orchestrator,
    )

    # --------------------------------------------------
    # Recovery case
    # --------------------------------------------------

    case = Case(
        case_id="CASE-0051",
        source="voice_test",
        amount=19262.94,
        customer_reference="CUSTOMER-0051",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )

    context = RecoveryContext(
        case_id=case.case_id,
        customer_name="Raj Kumar",
        amount=case.amount,
        failure_type=case.failure_type.value,
        urgency_score=70,
        value_score=80,
        retry_count=1,
        recovery_status="pending",
    )

    session = ConversationSession(
        session_id="SESSION-VOICE-0051",
        case_id=case.case_id,
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    # --------------------------------------------------
    # Run complete voice pipeline
    # --------------------------------------------------

    result = pipeline.process(
        input_audio="audio/test_hinglish.mp3",
        output_audio=(
            "audio/output/"
            "test_voice_pipeline_full.mp3"
        ),
        context=context,
        session=session,
        case=case,
    )

    print("\n=== VASOOLI FULL VOICE PIPELINE ===")

    print(
        f"Case:       {result['case_id']}"
    )

    print(
        f"Customer:   {result['transcript']}"
    )

    print(
        f"Intent:     "
        f"{result['intent'].intent.value}"
    )

    print(
        f"Confidence: "
        f"{result['intent'].confidence}"
    )

    print(
        f"State:      "
        f"{result['state'].value}"
    )

    print(
        f"Action:     "
        f"{result['action'].value}"
    )

    execution = result["execution_result"]

    if execution is not None:

        if hasattr(
            execution,
            "status",
        ):
            status = execution.status

            if hasattr(status, "value"):
                status = status.value

            print(
                f"Execution:  {status}"
            )

        if getattr(
            execution,
            "payment_url",
            None,
        ):
            print(
                f"Payment URL: "
                f"{execution.payment_url}"
            )

    print(
        f"Agent:      "
        f"{result['response_text']}"
    )

    print(
        f"Audio:      "
        f"{result['audio_path']}"
    )


if __name__ == "__main__":
    main()