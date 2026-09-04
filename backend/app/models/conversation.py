from pydantic import BaseModel, Field

from app.models.conversation_state import ConversationState


class ConversationTurn(BaseModel):
    role: str
    content: str


class ConversationSession(BaseModel):
    session_id: str
    case_id: str

    state: ConversationState = (
        ConversationState.START
    )

    turns: list[ConversationTurn] = Field(
        default_factory=list
    )

    turn_count: int = 0

    payment_link_id: str | None = None

    def add_turn(
        self,
        role: str,
        content: str,
    ) -> None:

        self.turns.append(
            ConversationTurn(
                role=role,
                content=content,
            )
        )

        self.turn_count += 1