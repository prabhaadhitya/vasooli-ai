from enum import Enum

from pydantic import BaseModel


class PaymentStatus(str, Enum):
    PAID = "paid"
    PENDING = "pending"
    FAILED = "failed"
    NOT_FOUND = "not_found"


class PaymentStatusResult(BaseModel):
    status: PaymentStatus
    payment_link_id: str
    amount: float | None = None
    message: str