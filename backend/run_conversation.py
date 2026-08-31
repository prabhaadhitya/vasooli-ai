from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.voice_context import RecoveryContext
from app.providers.intent_factory import create_intent_classifier
from app.providers.voice_factory import create_voice_llm
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)


def main():
    intent_classifier = create_intent_classifier()
    llm = create_voice_llm()

    orchestrator = ConversationOrchestrator(
        intent_classifier=intent_classifier,
        llm=llm,
    )

    session = ConversationSession(
        session_id="SESSION-REAL-001",
        case_id="CASE-0051",
        state=ConversationState.DISCUSSING_PAYMENT,
    )

    context = RecoveryContext(
        case_id="CASE-0051",
        customer_name="Raj Kumar",
        amount=19262.94,
        failure_type="soft_decline",
        urgency_score=70,
        value_score=80,
        retry_count=1,
        recovery_status="pending",
    )

    customer_message = (
        "Haan ji, main abhi payment kar deta hoon."
    )

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=customer_message,
    )

    print("\n=== VASOOLI CONVERSATION ===")
    print(f"Customer: {customer_message}")
    print(f"Intent:   {result['intent'].intent.value}")
    print(f"Confidence: {result['intent'].confidence}")
    print(f"State:    {result['state'].value}")
    print(f"Agent:    {result['response_text']}")
    print(f"Turns:    {result['turn_count']}")


if __name__ == "__main__":
    main()