from datetime import datetime

from pydantic import BaseModel, Field

from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)


class RecoveryEvent(BaseModel):
    case_id: str

    from_state: RecoveryLifecycleState
    to_state: RecoveryLifecycleState

    event: str

    reason: str

    created_at: datetime = Field(
        default_factory=datetime.now
    )