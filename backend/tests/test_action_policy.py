from app.models.agent_action import AgentAction
from app.models.voice_intent import CustomerIntent
from app.services.action_policy import determine_action


def test_payment_confirmation_records_commitment():

    action = determine_action(
        CustomerIntent.CONFIRMS_PAYMENT
    )

    assert action == (
        AgentAction.RECORD_PAYMENT_COMMITMENT
    )


def test_payment_already_made_checks_status():

    action = determine_action(
        CustomerIntent.PAYMENT_ALREADY_MADE
    )

    assert action == (
        AgentAction.CHECK_PAYMENT_STATUS
    )


def test_payment_link_request_creates_link():

    action = determine_action(
        CustomerIntent.WANTS_PAYMENT_LINK
    )

    assert action == (
        AgentAction.CREATE_PAYMENT_LINK
    )


def test_dispute_escalates():

    action = determine_action(
        CustomerIntent.DISPUTES_PAYMENT
    )

    assert action == (
        AgentAction.ESCALATE_TO_HUMAN
    )


def test_cannot_pay_escalates():

    action = determine_action(
        CustomerIntent.CANNOT_PAY
    )

    assert action == (
        AgentAction.ESCALATE_TO_HUMAN
    )


def test_unknown_has_no_action():

    action = determine_action(
        CustomerIntent.UNKNOWN
    )

    assert action == AgentAction.NONE