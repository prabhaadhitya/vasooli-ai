from datetime import datetime

from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.models.case import Case, FailureType
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.voice_context import RecoveryContext
from app.providers.intent_factory import create_intent_classifier
from app.providers.voice_factory import create_voice_llm
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.razorpay_client import RazorpayClient
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)


def main():

    intent_classifier = create_intent_classifier()
    llm = create_voice_llm()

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

    orchestrator = ConversationOrchestrator(
        intent_classifier=intent_classifier,
        llm=llm,
        action_executor=action_executor,
    )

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
    )

    session = ConversationSession(
        session_id="SESSION-VOICE-LINK-001",
        case_id=case.case_id,
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    customer_message = (
        "Payment link bhej dijiye."
    )

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=customer_message,
        case=case,
        customer_consented=False,
    )

    print("\n=== VASOOLI PAYMENT-LINK ACTION ===")
    print(f"Customer:   {customer_message}")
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

    if execution:
        print(
            f"Execution:  "
            f"{execution.status}"
        )
        print(
            f"Reference:  "
            f"{execution.reference}"
        )
        print(
            f"Payment URL: "
            f"{execution.payment_url}"
        )

    print(
        f"Agent:      "
        f"{result['response_text']}"
    )


if __name__ == "__main__":
    main()