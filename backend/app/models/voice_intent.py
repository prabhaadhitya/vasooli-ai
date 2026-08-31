from enum import Enum

from pydantic import BaseModel, Field


class CustomerIntent(str, Enum):
    CONFIRMS_PAYMENT = "confirms_payment"

    PAYMENT_ALREADY_MADE = (
        "payment_already_made"
    )

    WANTS_PAYMENT_LINK = "wants_payment_link"

    NEEDS_MORE_TIME = "needs_more_time"

    CANNOT_PAY = "cannot_pay"

    DISPUTES_PAYMENT = "disputes_payment"

    ASKS_WHY = "asks_why"

    DECLINES = "declines"

    UNKNOWN = "unknown"


class IntentResult(BaseModel):
    intent: CustomerIntent

    confidence: float = Field(
        ge=0,
        le=1,
    )

    reasoning: str