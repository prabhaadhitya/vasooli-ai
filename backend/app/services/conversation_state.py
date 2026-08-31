from app.models.conversation_state import ConversationState
from app.models.voice_intent import CustomerIntent


def transition_state(
    current_state: ConversationState,
    intent: CustomerIntent,
) -> ConversationState:

    if intent == CustomerIntent.CONFIRMS_PAYMENT:
        return ConversationState.PAYMENT_COMMITMENT

    if intent == CustomerIntent.WANTS_PAYMENT_LINK:
        return ConversationState.PAYMENT_LINK_REQUESTED

    if intent == CustomerIntent.NEEDS_MORE_TIME:
        return ConversationState.NEEDS_MORE_TIME

    if intent == CustomerIntent.CANNOT_PAY:
        return ConversationState.PAYMENT_DIFFICULTY

    if intent == CustomerIntent.DISPUTES_PAYMENT:
        return ConversationState.DISPUTED

    if intent == CustomerIntent.DECLINES:
        return ConversationState.DECLINED

    return current_state