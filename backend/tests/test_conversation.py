from app.models.conversation import (
    ConversationSession,
)
from app.models.conversation_state import (
    ConversationState,
)


def test_new_conversation_session():

    session = ConversationSession(
        session_id="SESSION-001",
        case_id="CASE-TEST",
    )

    assert session.session_id == "SESSION-001"
    assert session.case_id == "CASE-TEST"
    assert session.state == ConversationState.START
    assert session.turn_count == 0
    assert session.turns == []


def test_add_conversation_turn():

    session = ConversationSession(
        session_id="SESSION-001",
        case_id="CASE-TEST",
    )

    session.add_turn(
        "customer",
        "Haan ji, main abhi payment kar deta hoon.",
    )

    assert session.turn_count == 1
    assert len(session.turns) == 1
    assert session.turns[0].role == "customer"
    assert (
        session.turns[0].content
        == "Haan ji, main abhi payment kar deta hoon."
    )


def test_multiple_conversation_turns():

    session = ConversationSession(
        session_id="SESSION-001",
        case_id="CASE-TEST",
    )

    session.add_turn(
        "customer",
        "Payment fail ho gaya.",
    )

    session.add_turn(
        "agent",
        "Main aapki madad karta hoon.",
    )

    assert session.turn_count == 2
    assert len(session.turns) == 2