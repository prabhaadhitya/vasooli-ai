from app.models.agent_action import AgentAction
from app.models.routing import RecoveryAction


def map_voice_action_to_recovery_action(
    action: AgentAction,
) -> RecoveryAction | None:

    if action == AgentAction.CREATE_PAYMENT_LINK:
        return RecoveryAction.VOICE_WITH_SMS_LINK

    return None