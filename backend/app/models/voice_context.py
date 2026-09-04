from pydantic import BaseModel, Field

from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)


class RecoveryContext(BaseModel):
    case_id: str

    customer_name: str

    # Customer phone number used for recovery SMS.
    #
    # Optional for backward compatibility because existing
    # recovery contexts may not have contact information yet.
    customer_phone: str | None = None

    amount: float

    currency: str = "INR"

    failure_type: str

    urgency_score: float = Field(
        ge=0,
        le=100,
    )

    value_score: float = Field(
        ge=0,
        le=100,
    )

    retry_count: int = 0

    # Current financial recovery lifecycle.
    #
    # This is intentionally separate from
    # ConversationSession.state.
    recovery_lifecycle_state: RecoveryLifecycleState = (
        RecoveryLifecycleState.NEW
    )

    # Backward-compatible human-readable status.
    recovery_status: str = "pending"

    payment_link: str | None = None

    payment_link_id: str | None = None
    
    audit_id: int | None = None