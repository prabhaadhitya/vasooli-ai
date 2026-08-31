from pydantic import BaseModel, Field

from app.models.case import Case
from app.models.routing import RecoveryAction
from app.orchestration.recovery_orchestrator import (
    RecoveryResult,
)
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)


class ReportBreakdown(BaseModel):
    total_cases: int = 0
    amount_at_risk: float = 0.0
    amount_recovered: float = 0.0
    recovery_rate: float = 0.0


class BatchReport(BaseModel):
    total_cases: int = 0
    total_amount_at_risk: float = 0.0
    total_amount_recovered: float = 0.0
    recovery_rate: float = 0.0

    by_failure_type: dict[
        str,
        ReportBreakdown,
    ] = Field(default_factory=dict)

    by_action: dict[
        str,
        ReportBreakdown,
    ] = Field(default_factory=dict)

    by_lifecycle_state: dict[
        str,
        ReportBreakdown,
    ] = Field(default_factory=dict)


def _calculate_recovery_rate(
    amount_recovered: float,
    amount_at_risk: float,
) -> float:

    if amount_at_risk <= 0:
        return 0.0

    return (
        amount_recovered
        / amount_at_risk
        * 100
    )


def _is_recovered(
    result: RecoveryResult,
) -> bool:

    if (
        result.lifecycle_state
        == RecoveryLifecycleState.RECOVERED
    ):
        return True

    execution_result = (
        result.execution_result
    )

    if isinstance(
        execution_result,
        dict,
    ):
        return (
            execution_result.get("status")
            == "paid"
        )

    status = getattr(
        execution_result,
        "status",
        None,
    )

    if hasattr(status, "value"):
        status = status.value

    return status == "paid"


def _get_recovered_amount(
    case: Case,
    result: RecoveryResult,
) -> float:

    if not _is_recovered(result):
        return 0.0

    execution_result = (
        result.execution_result
    )

    if isinstance(
        execution_result,
        dict,
    ):
        amount = execution_result.get(
            "amount"
        )

        if amount is not None:
            return float(amount)

    amount = getattr(
        execution_result,
        "amount",
        None,
    )

    if amount is not None:
        return float(amount)

    # A RECOVERED lifecycle state without an
    # explicit verified amount represents
    # recovery of the case amount.
    return float(case.amount)


def _add_to_breakdown(
    breakdowns: dict[str, ReportBreakdown],
    key: str,
    case: Case,
    recovered_amount: float,
) -> None:

    if key not in breakdowns:
        breakdowns[key] = ReportBreakdown()

    breakdown = breakdowns[key]

    breakdown.total_cases += 1
    breakdown.amount_at_risk += case.amount
    breakdown.amount_recovered += (
        recovered_amount
    )

    breakdown.recovery_rate = (
        _calculate_recovery_rate(
            breakdown.amount_recovered,
            breakdown.amount_at_risk,
        )
    )


def generate_batch_report(
    cases: list[Case],
    results: list[RecoveryResult],
) -> BatchReport:

    results_by_case_id = {
        result.case_id: result
        for result in results
    }

    total_cases = len(cases)

    total_amount_at_risk = sum(
        case.amount
        for case in cases
    )

    total_amount_recovered = 0.0

    by_failure_type: dict[
        str,
        ReportBreakdown,
    ] = {}

    by_action: dict[
        str,
        ReportBreakdown,
    ] = {}

    by_lifecycle_state: dict[
        str,
        ReportBreakdown,
    ] = {}

    for case in cases:

        result = results_by_case_id.get(
            case.case_id
        )

        if result is None:
            recovered_amount = 0.0

            lifecycle_state = (
                "unknown"
            )

            action = "unknown"

        else:

            recovered_amount = (
                _get_recovered_amount(
                    case,
                    result,
                )
            )

            lifecycle_state = (
                result.lifecycle_state.value
            )

            action = (
                result.routing_decision
                .action
                .value
            )

        total_amount_recovered += (
            recovered_amount
        )

        failure_type = (
            case.failure_type.value
            if case.failure_type is not None
            else "unknown"
        )

        _add_to_breakdown(
            by_failure_type,
            failure_type,
            case,
            recovered_amount,
        )

        _add_to_breakdown(
            by_action,
            action,
            case,
            recovered_amount,
        )

        _add_to_breakdown(
            by_lifecycle_state,
            lifecycle_state,
            case,
            recovered_amount,
        )

    return BatchReport(
        total_cases=total_cases,
        total_amount_at_risk=(
            total_amount_at_risk
        ),
        total_amount_recovered=(
            total_amount_recovered
        ),
        recovery_rate=(
            _calculate_recovery_rate(
                total_amount_recovered,
                total_amount_at_risk,
            )
        ),
        by_failure_type=(
            by_failure_type
        ),
        by_action=(
            by_action
        ),
        by_lifecycle_state=(
            by_lifecycle_state
        ),
    )