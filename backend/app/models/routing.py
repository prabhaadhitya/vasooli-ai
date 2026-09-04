from enum import Enum

from pydantic import BaseModel

from app.models.case import FailureType


class RecoveryAction(str, Enum):
    AUTO_RETRY = "auto_retry"
    VOICE_WITH_SMS_LINK = "voice_with_sms_link"

class RoutingDecision(BaseModel):
    case_id: str
    failure_type: FailureType
    action: RecoveryAction
    rule_triggered: str
    reason: str