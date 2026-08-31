from app.models.agent_action import AgentAction
from app.models.voice_intent import CustomerIntent


def determine_action(
    intent: CustomerIntent,
) -> AgentAction:

    if intent == CustomerIntent.CONFIRMS_PAYMENT:
        return AgentAction.RECORD_PAYMENT_COMMITMENT

    if intent == CustomerIntent.PAYMENT_ALREADY_MADE:
        return AgentAction.CHECK_PAYMENT_STATUS

    if intent == CustomerIntent.WANTS_PAYMENT_LINK:
        return AgentAction.CREATE_PAYMENT_LINK

    if intent == CustomerIntent.DISPUTES_PAYMENT:
        return AgentAction.ESCALATE_TO_HUMAN

    if intent == CustomerIntent.CANNOT_PAY:
        return AgentAction.ESCALATE_TO_HUMAN

    return AgentAction.NONE