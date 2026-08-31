from datetime import datetime

from app.audit.storage import AuditStorage
from app.models.audit import AuditLogEntry
from app.models.recovery_event import (
    RecoveryEvent,
)

class AuditLogger:

    def __init__(
        self,
        storage: AuditStorage,
    ):
        self.storage = storage

    def log(
        self,
        entry: AuditLogEntry,
    ) -> None:

        self.storage.save(
            entry.model_dump(
                mode="json"
            )
        )

    def log_diagnosis(
        self,
        case_id: str,
        diagnosis_result: str,
        diagnosis_reasoning: str,
    ) -> None:

        entry = AuditLogEntry(
            case_id=case_id,
            diagnosis_result=(
                diagnosis_result
            ),
            diagnosis_reasoning=(
                diagnosis_reasoning
            ),
            detected_at=datetime.now(),
        )

        self.log(entry)

    def log_conversation(
        self,
        case_id: str,
        customer_message: str,
        customer_intent: str,
        intent_confidence: float,
        action_taken: str,
        action_outcome: str | None,
        agent_response: str,
    ) -> None:

        entry = AuditLogEntry(
            case_id=case_id,

            transcript_reference=(
                customer_message
            ),

            customer_intent=(
                customer_intent
            ),

            intent_confidence=(
                intent_confidence
            ),

            routing_decision=(
                action_taken
            ),

            routing_rule_triggered=(
                "voice_intent_policy"
            ),

            action_taken=(
                action_taken
            ),

            action_outcome=(
                action_outcome
            ),

            agent_response=(
                agent_response
            ),

            detected_at=datetime.now(),
            actioned_at=datetime.now(),
            resolved_at=datetime.now(),
        )

        self.log(entry)

    def log_routing(
        self,
        case_id: str,
        routing_decision: str,
        routing_rule_triggered: str,
    ) -> None:

        entry = AuditLogEntry(
            case_id=case_id,
            routing_decision=(
                routing_decision
            ),
            routing_rule_triggered=(
                routing_rule_triggered
            ),
            detected_at=datetime.now(),
        )

        self.log(entry)

    def log_action(
        self,
        case_id: str,
        action_taken: str,
        action_outcome: str,
    ) -> None:

        entry = AuditLogEntry(
            case_id=case_id,
            action_taken=action_taken,
            action_outcome=(
                action_outcome
            ),
            actioned_at=datetime.now(),
        )

        self.log(entry)

    def log_transcript(
        self,
        case_id: str,
        transcript_reference: str,
    ) -> None:

        entry = AuditLogEntry(
            case_id=case_id,
            transcript_reference=(
                transcript_reference
            ),
        )

        self.log(entry)

    def get_case_logs(
        self,
        case_id: str,
    ) -> list[dict]:

        return self.storage.get_case_logs(
            case_id
        )
    
    def log_recovery_event(
        self,
        case_id: str,
        from_state,
        to_state,
        event: str,
        reason: str,
    ) -> None:

        recovery_event = RecoveryEvent(
            case_id=case_id,
            from_state=from_state,
            to_state=to_state,
            event=event,
            reason=reason,
        )

        self.storage.save_recovery_event(
            recovery_event
        )

    def get_recovery_events(
        self,
        case_id: str,
    ) -> list[dict]:

        return self.storage.get_recovery_events(
            case_id
        )