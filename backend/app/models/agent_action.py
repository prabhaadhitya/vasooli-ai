from enum import Enum

from pydantic import BaseModel


class AgentAction(str, Enum):
    NONE = "none"

    RECORD_PAYMENT_COMMITMENT = (
        "record_payment_commitment"
    )

    CREATE_PAYMENT_LINK = (
        "create_payment_link"
    )

    CHECK_PAYMENT_STATUS = (
        "check_payment_status"
    )

    ESCALATE_TO_HUMAN = (
        "escalate_to_human"
    )


class ActionDecision(BaseModel):
    action: AgentAction
    reasoning: str