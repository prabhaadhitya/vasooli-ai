from app.models.conversation_state import ConversationState
from app.models.voice_intent import CustomerIntent
from app.services.conversation_state import transition_state


def test_payment_confirmation_transition():

    state = transition_state(
        ConversationState.DISCUSSING_PAYMENT,
        CustomerIntent.CONFIRMS_PAYMENT,
    )

    assert state == ConversationState.PAYMENT_COMMITMENT


def test_payment_link_transition():

    state = transition_state(
        ConversationState.DISCUSSING_PAYMENT,
        CustomerIntent.WANTS_PAYMENT_LINK,
    )

    assert state == ConversationState.PAYMENT_LINK_REQUESTED


def test_cannot_pay_transition():

    state = transition_state(
        ConversationState.DISCUSSING_PAYMENT,
        CustomerIntent.CANNOT_PAY,
    )

    assert state == ConversationState.PAYMENT_DIFFICULTY


def test_unknown_keeps_current_state():

    state = transition_state(
        ConversationState.DISCUSSING_PAYMENT,
        CustomerIntent.UNKNOWN,
    )

    assert state == ConversationState.DISCUSSING_PAYMENT