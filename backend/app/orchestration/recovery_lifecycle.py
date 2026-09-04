from enum import Enum


class RecoveryLifecycleState(str, Enum):
    NEW = "new"
    DIAGNOSED = "diagnosed"
    RECOVERY_PLANNED = "recovery_planned"
    OUTREACH_PENDING = "outreach_pending"
    IN_CONVERSATION = "in_conversation"
    PAYMENT_COMMITMENT = "payment_commitment"
    CUSTOMER_RESPONSE = "customer_response"
    PAYMENT_PENDING = "payment_pending"
    PAYMENT_VERIFICATION = "payment_verification"
    RECOVERED = "recovered"
    FAILED = "failed"
    DISPUTED = "disputed"
    ESCALATED = "escalated"
    CUSTOMER_DECLINED = "customer_declined"


_TRANSITIONS: dict[
    RecoveryLifecycleState,
    dict[str, RecoveryLifecycleState],
] = {
    RecoveryLifecycleState.NEW: {
        "diagnosis_completed": (
            RecoveryLifecycleState.DIAGNOSED
        ),
        "conversation_started": (
            RecoveryLifecycleState.IN_CONVERSATION
        ),
    },

    RecoveryLifecycleState.DIAGNOSED: {
        "recovery_planned": (
            RecoveryLifecycleState.RECOVERY_PLANNED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
        "conversation_started": (
            RecoveryLifecycleState.IN_CONVERSATION
        ),
    },

    RecoveryLifecycleState.RECOVERY_PLANNED: {
        "outreach_started": (
            RecoveryLifecycleState.OUTREACH_PENDING
        ),
        "recovery_executed": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
        "conversation_started": (
            RecoveryLifecycleState.IN_CONVERSATION
        ),
    },

    RecoveryLifecycleState.OUTREACH_PENDING: {
        "conversation_started": (
            RecoveryLifecycleState.IN_CONVERSATION
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.IN_CONVERSATION: {
        "payment_commitment": (
            RecoveryLifecycleState.PAYMENT_COMMITMENT
        ),
        "customer_response": (
            RecoveryLifecycleState.CUSTOMER_RESPONSE
        ),
        "payment_claimed": (
            RecoveryLifecycleState.PAYMENT_VERIFICATION
        ),
        "payment_link_created": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "customer_disputed": (
            RecoveryLifecycleState.DISPUTED
        ),
        "customer_declined": (
            RecoveryLifecycleState.CUSTOMER_DECLINED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.PAYMENT_COMMITMENT: {
        "payment_pending": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "payment_link_created": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "verify_payment": (
            RecoveryLifecycleState.PAYMENT_VERIFICATION
        ),
        "customer_disputed": (
            RecoveryLifecycleState.DISPUTED
        ),
        "customer_declined": (
            RecoveryLifecycleState.CUSTOMER_DECLINED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.CUSTOMER_RESPONSE: {
        "payment_commitment": (
            RecoveryLifecycleState.PAYMENT_COMMITMENT
        ),
        "payment_claimed": (
            RecoveryLifecycleState.PAYMENT_VERIFICATION
        ),
        "payment_link_created": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "customer_disputed": (
            RecoveryLifecycleState.DISPUTED
        ),
        "customer_declined": (
            RecoveryLifecycleState.CUSTOMER_DECLINED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.PAYMENT_PENDING: {
        "verify_payment": (
            RecoveryLifecycleState.PAYMENT_VERIFICATION
        ),
        "customer_disputed": (
            RecoveryLifecycleState.DISPUTED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.PAYMENT_VERIFICATION: {
        "payment_verified_paid": (
            RecoveryLifecycleState.RECOVERED
        ),
        "payment_verified_failed": (
            RecoveryLifecycleState.FAILED
        ),
        "payment_verified_pending": (
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        "customer_disputed": (
            RecoveryLifecycleState.DISPUTED
        ),
        "human_escalation": (
            RecoveryLifecycleState.ESCALATED
        ),
    },

    RecoveryLifecycleState.RECOVERED: {},
    RecoveryLifecycleState.FAILED: {},
    RecoveryLifecycleState.DISPUTED: {},
    RecoveryLifecycleState.ESCALATED: {},
    RecoveryLifecycleState.CUSTOMER_DECLINED: {},
}


def transition_recovery_state(
    current_state: RecoveryLifecycleState,
    event: str,
) -> RecoveryLifecycleState:

    transitions = _TRANSITIONS.get(
        current_state,
        {},
    )

    next_state = transitions.get(event)

    if next_state is None:
        raise ValueError(
            f"Invalid recovery lifecycle transition: "
            f"{current_state.value} + {event}"
        )

    return next_state