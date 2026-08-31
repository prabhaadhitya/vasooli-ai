from enum import Enum

from pydantic import BaseModel


class ConsentStatus(str, Enum):
    NOT_REQUESTED = "not_requested"
    PENDING = "pending"
    GRANTED = "granted"
    DECLINED = "declined"


class ConsentRecord(BaseModel):
    case_id: str
    status: ConsentStatus
    source: str