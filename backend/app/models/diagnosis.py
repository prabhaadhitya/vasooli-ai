from pydantic import BaseModel, Field

from app.models.case import FailureType


class DiagnosisResult(BaseModel):
    case_id: str
    failure_type: FailureType
    urgency_score: float = Field(ge=0, le=100)
    value_score: float = Field(ge=0, le=100)
    reasoning: str