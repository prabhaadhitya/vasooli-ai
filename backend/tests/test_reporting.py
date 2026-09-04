from datetime import datetime

from app.models.case import Case, FailureType
from app.models.routing import (
    RecoveryAction,
    RoutingDecision,
)
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)
from app.orchestration.recovery_orchestrator import (
    RecoveryResult,
)
from app.reporting.batch_report import (
    generate_batch_report,
)


def create_case(
    case_id: str,
    amount: float,
    failure_type: FailureType,
) -> Case:

    return Case(
        case_id=case_id,
        source="synthetic",
        amount=amount,
        customer_reference=f"CUSTOMER-{case_id}",
        failure_type=failure_type,
        timestamp=datetime.now(),
    )


def create_result(
    case: Case,
    action: RecoveryAction,
    lifecycle_state: RecoveryLifecycleState,
    recovered: bool = False,
):

    execution_result = None

    if recovered:
        execution_result = {
            "status": "paid",
            "amount": case.amount,
        }

    decision = RoutingDecision(
        case_id=case.case_id,
        failure_type=case.failure_type,
        action=action,
        rule_triggered="test_rule",
        reason="Test recovery decision.",
    )

    return RecoveryResult(
        case_id=case.case_id,
        lifecycle_state=lifecycle_state,
        diagnosis={
            "failure_type": case.failure_type.value,
        },
        routing_decision=decision,
        execution_result=execution_result,
        escalation_required=(
            lifecycle_state
            == RecoveryLifecycleState.ESCALATED
        ),
        reason="Test result.",
    )


def test_batch_report_calculates_headline_metrics():

    cases = [
        create_case(
            "CASE-001",
            1000,
            FailureType.SOFT_DECLINE,
        ),
        create_case(
            "CASE-002",
            2000,
            FailureType.HARD_DECLINE,
        ),
        create_case(
            "CASE-003",
            3000,
            FailureType.SOFT_DECLINE,
        ),
    ]

    results = [
        create_result(
            cases[0],
            RecoveryAction.AUTO_RETRY,
            RecoveryLifecycleState.RECOVERED,
            recovered=True,
        ),
        create_result(
            cases[1],
            RecoveryAction.VOICE_WITH_SMS_LINK,
            RecoveryLifecycleState.PAYMENT_PENDING,
        ),
        create_result(
            cases[2],
            RecoveryAction.VOICE_WITH_SMS_LINK,
            RecoveryLifecycleState.ESCALATED,
        ),
    ]

    report = generate_batch_report(
        cases=cases,
        results=results,
    )

    assert report.total_cases == 3
    assert report.total_amount_at_risk == 6000
    assert report.total_amount_recovered == 1000
    assert report.recovery_rate == (
        1000 / 6000 * 100
    )


def test_batch_report_breaks_down_by_failure_type():

    cases = [
        create_case(
            "CASE-001",
            1000,
            FailureType.SOFT_DECLINE,
        ),
        create_case(
            "CASE-002",
            2000,
            FailureType.SOFT_DECLINE,
        ),
        create_case(
            "CASE-003",
            3000,
            FailureType.HARD_DECLINE,
        ),
    ]

    results = [
        create_result(
            cases[0],
            RecoveryAction.AUTO_RETRY,
            RecoveryLifecycleState.RECOVERED,
            recovered=True,
        ),
        create_result(
            cases[1],
            RecoveryAction.VOICE_WITH_SMS_LINK,
            RecoveryLifecycleState.PAYMENT_PENDING,
        ),
        create_result(
            cases[2],
            RecoveryAction.VOICE_WITH_SMS_LINK,
            RecoveryLifecycleState.ESCALATED,
        ),
    ]

    report = generate_batch_report(
        cases=cases,
        results=results,
    )

    assert (
        report.by_failure_type[
            "soft_decline"
        ].total_cases
        == 2
    )

    assert (
        report.by_failure_type[
            "soft_decline"
        ].amount_at_risk
        == 3000
    )

    assert (
        report.by_failure_type[
            "soft_decline"
        ].amount_recovered
        == 1000
    )

    assert (
        report.by_failure_type[
            "hard_decline"
        ].total_cases
        == 1
    )


def test_batch_report_breaks_down_by_action():

    cases = [
        create_case(
            "CASE-001",
            1000,
            FailureType.SOFT_DECLINE,
        ),
        create_case(
            "CASE-002",
            2000,
            FailureType.HARD_DECLINE,
        ),
    ]

    results = [
        create_result(
            cases[0],
            RecoveryAction.AUTO_RETRY,
            RecoveryLifecycleState.RECOVERED,
            recovered=True,
        ),
        create_result(
            cases[1],
            RecoveryAction.VOICE_WITH_SMS_LINK,
            RecoveryLifecycleState.PAYMENT_PENDING,
        ),
    ]

    report = generate_batch_report(
        cases=cases,
        results=results,
    )

    assert (
        report.by_action[
            "auto_retry"
        ].total_cases
        == 1
    )

    assert (
        report.by_action[
            "voice_with_sms_link"
        ].total_cases
        == 1
    )


def test_batch_report_does_not_count_payment_pending_as_recovered():

    case = create_case(
        "CASE-001",
        5000,
        FailureType.SOFT_DECLINE,
    )

    result = create_result(
        case,
        RecoveryAction.VOICE_WITH_SMS_LINK,
        RecoveryLifecycleState.PAYMENT_PENDING,
        recovered=False,
    )

    report = generate_batch_report(
        cases=[case],
        results=[result],
    )

    assert report.total_amount_at_risk == 5000
    assert report.total_amount_recovered == 0
    assert report.recovery_rate == 0