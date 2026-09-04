from datetime import datetime

from pydantic import BaseModel


class AuditLogEntry(BaseModel):
    case_id: str
    causation_id: int | None = None
    previous_hash: str | None = None
    hash: str | None = None

    # Conversation
    transcript_reference: str | None = None
    customer_intent: str | None = None
    intent_confidence: float | None = None
    agent_response: str | None = None

    # Diagnosis
    diagnosis_result: str | None = None
    diagnosis_reasoning: str | None = None

    # Routing / action
    routing_decision: str | None = None
    routing_rule_triggered: str | None = None
    action_taken: str | None = None
    action_outcome: str | None = None

    # Timestamps
    detected_at: datetime | None = None
    actioned_at: datetime | None = None
    resolved_at: datetime | None = None