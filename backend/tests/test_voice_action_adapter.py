from app.models.agent_action import AgentAction
from app.models.routing import RecoveryAction
from app.services.voice_action_adapter import (
    map_voice_action_to_recovery_action,
)


def test_create_payment_link_maps_to_voice_with_sms_link():

    result = map_voice_action_to_recovery_action(
        AgentAction.CREATE_PAYMENT_LINK
    )

    assert (
        result
        == RecoveryAction.VOICE_WITH_SMS_LINK
    )


def test_record_payment_commitment_has_no_execution_action():

    result = map_voice_action_to_recovery_action(
        AgentAction.RECORD_PAYMENT_COMMITMENT
    )

    assert result is None


def test_check_payment_status_has_no_execution_action():

    result = map_voice_action_to_recovery_action(
        AgentAction.CHECK_PAYMENT_STATUS
    )

    assert result is None


def test_escalation_has_no_execution_action():

    result = map_voice_action_to_recovery_action(
        AgentAction.ESCALATE_TO_HUMAN
    )

    assert result is None


def test_none_has_no_execution_action():

    result = map_voice_action_to_recovery_action(
        AgentAction.NONE
    )

    assert result is None