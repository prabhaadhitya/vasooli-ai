from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class FailureType(str, Enum):
    SOFT_DECLINE = "soft_decline"
    HARD_DECLINE = "hard_decline"
    CHECKOUT_ABANDONMENT = "checkout_abandonment"
    MANDATE_FAILURE = "mandate_failure"
    OVERDUE_RECEIVABLE = "overdue_receivable"


class RetryRecord(BaseModel):
    count: int = 0
    previous_actions: list[str] = Field(default_factory=list)


class Case(BaseModel):
    case_id: str
    source: str
    amount: float = Field(gt=0)
    customer_reference: str
    customer_phone: str | None = None
    failure_type: FailureType | None = None
    timestamp: datetime
    retry_history: RetryRecord = Field(default_factory=RetryRecord)