import pytest

from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
    transition_recovery_state,
)


def test_new_case_can_be_diagnosed():

    assert transition_recovery_state(
        RecoveryLifecycleState.NEW,
        "diagnosis_completed",
    ) == RecoveryLifecycleState.DIAGNOSED


def test_diagnosed_case_can_be_planned():

    assert transition_recovery_state(
        RecoveryLifecycleState.DIAGNOSED,
        "recovery_planned",
    ) == RecoveryLifecycleState.RECOVERY_PLANNED


def test_recovery_plan_can_move_to_outreach():

    assert transition_recovery_state(
        RecoveryLifecycleState.RECOVERY_PLANNED,
        "outreach_started",
    ) == RecoveryLifecycleState.OUTREACH_PENDING


def test_outreach_can_enter_conversation():

    assert transition_recovery_state(
        RecoveryLifecycleState.OUTREACH_PENDING,
        "conversation_started",
    ) == RecoveryLifecycleState.IN_CONVERSATION


def test_conversation_payment_commitment():

    assert transition_recovery_state(
        RecoveryLifecycleState.IN_CONVERSATION,
        "payment_commitment",
    ) == RecoveryLifecycleState.PAYMENT_COMMITMENT


def test_conversation_customer_response():

    assert transition_recovery_state(
        RecoveryLifecycleState.IN_CONVERSATION,
        "customer_response",
    ) == RecoveryLifecycleState.CUSTOMER_RESPONSE


def test_payment_commitment_moves_to_payment_pending():

    assert transition_recovery_state(
        RecoveryLifecycleState.PAYMENT_COMMITMENT,
        "payment_pending",
    ) == RecoveryLifecycleState.PAYMENT_PENDING


def test_payment_pending_moves_to_verification():

    assert transition_recovery_state(
        RecoveryLifecycleState.PAYMENT_PENDING,
        "verify_payment",
    ) == RecoveryLifecycleState.PAYMENT_VERIFICATION


def test_customer_claim_never_recovers_case():

    state = transition_recovery_state(
        RecoveryLifecycleState.IN_CONVERSATION,
        "payment_claimed",
    )

    assert state == (
        RecoveryLifecycleState.PAYMENT_VERIFICATION
    )


def test_verified_paid_recovers_case():

    assert transition_recovery_state(
        RecoveryLifecycleState.PAYMENT_VERIFICATION,
        "payment_verified_paid",
    ) == RecoveryLifecycleState.RECOVERED


def test_verified_failed_payment_fails_case():

    assert transition_recovery_state(
        RecoveryLifecycleState.PAYMENT_VERIFICATION,
        "payment_verified_failed",
    ) == RecoveryLifecycleState.FAILED


def test_dispute_moves_to_disputed():

    assert transition_recovery_state(
        RecoveryLifecycleState.IN_CONVERSATION,
        "customer_disputed",
    ) == RecoveryLifecycleState.DISPUTED


def test_decline_moves_to_customer_declined():

    assert transition_recovery_state(
        RecoveryLifecycleState.IN_CONVERSATION,
        "customer_declined",
    ) == RecoveryLifecycleState.CUSTOMER_DECLINED


def test_escalation_moves_to_escalated():

    assert transition_recovery_state(
        RecoveryLifecycleState.RECOVERY_PLANNED,
        "human_escalation",
    ) == RecoveryLifecycleState.ESCALATED


def test_terminal_recovered_state_cannot_continue():

    with pytest.raises(ValueError):

        transition_recovery_state(
            RecoveryLifecycleState.RECOVERED,
            "payment_pending",
        )


def test_terminal_disputed_state_cannot_continue():

    with pytest.raises(ValueError):

        transition_recovery_state(
            RecoveryLifecycleState.DISPUTED,
            "conversation_started",
        )


def test_invalid_transition_is_rejected():

    with pytest.raises(ValueError):

        transition_recovery_state(
            RecoveryLifecycleState.NEW,
            "payment_verified_paid",
        )