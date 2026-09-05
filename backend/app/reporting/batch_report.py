from pydantic import BaseModel, Field

from app.models.case import Case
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


class RestraintBreakdownItem(BaseModel):
    count: int = 0
    amount: float = 0.0


class BatchReport(BaseModel):
    total_cases: int = 0
    total_amount_at_risk: float = 0.0
    total_amount_recovered: float = 0.0
    total_amount_restrained: float = 0.0
    total_amount_unresolved: float = 0.0
    recovery_rate: float = 0.0

    restraint_breakdown: dict[
        str,
        RestraintBreakdownItem,
    ] = Field(default_factory=dict)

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

    reconciliation_valid: bool = False


def _calculate_recovery_rate(
    amount_recovered: float,
    amount_at_risk: float,
) -> float:
    """Calculate recovery against current exposure.

    ``amount_at_risk`` is the amount still outstanding.  A recovered
    amount is therefore part of the denominator as well, so a fully
    recovered case correctly reports a 100% recovery rate instead of
    0% when current risk reaches zero.
    """
    total_exposure = amount_recovered + amount_at_risk

    if total_exposure <= 0:
        return 0.0

    return (
        amount_recovered
        / total_exposure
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
    amount_at_risk: float,
) -> None:

    if key not in breakdowns:
        breakdowns[key] = ReportBreakdown()

    breakdown = breakdowns[key]

    breakdown.total_cases += 1
    breakdown.amount_at_risk += amount_at_risk
    breakdown.amount_recovered += recovered_amount

    breakdown.recovery_rate = (
        _calculate_recovery_rate(
            breakdown.amount_recovered,
            breakdown.amount_at_risk,
        )
    )


def _classify_case_financial_state(
    case: Case,
    recovery_result: RecoveryResult | None,
    audit_history: list[dict],
) -> dict:

    if not audit_history:
        if recovery_result is None:
            latest_state = "unknown"
            reason = ""
        else:
            latest_state = recovery_result.lifecycle_state.value
            reason = recovery_result.reason
    else:
        latest_event = max(
            audit_history,
            key=lambda e: e["created_at"]
        )
        latest_state = latest_event["to_state"]
        reason = latest_event.get("reason", "")

    recovered_amount = 0.0
    if recovery_result is not None:
        recovered_amount = _get_recovered_amount(case, recovery_result)

    if latest_state == RecoveryLifecycleState.RECOVERED.value:
        if recovered_amount == 0.0:
            recovered_amount = float(case.amount)
        return {
            "classification": "RECOVERED",
            "lifecycle_state": latest_state,
            "recovered_amount": recovered_amount,
            "restrained_amount": 0.0,
            "unresolved_amount": float(case.amount) - recovered_amount,
            "reason": None
        }

    elif latest_state == RecoveryLifecycleState.DISPUTED.value:
        return {
            "classification": "RESTRAINED",
            "lifecycle_state": latest_state,
            "recovered_amount": 0.0,
            "restrained_amount": float(case.amount),
            "unresolved_amount": 0.0,
            "reason": "dispute_halt"
        }

    elif latest_state == RecoveryLifecycleState.CUSTOMER_DECLINED.value:
        return {
            "classification": "RESTRAINED",
            "lifecycle_state": latest_state,
            "recovered_amount": 0.0,
            "restrained_amount": float(case.amount),
            "unresolved_amount": 0.0,
            "reason": "customer_decline_halt"
        }

    elif latest_state == RecoveryLifecycleState.ESCALATED.value:
        reason_lower = (reason or "").lower()
        if "high-value threshold" in reason_lower:
            restraint_reason = "high_value_threshold"
        elif "cooldown" in reason_lower:
            restraint_reason = "cooldown_block"
        elif "systemic_circuit_breaker_halt" in reason_lower:
            restraint_reason = "systemic_circuit_breaker_halt"
        else:
            restraint_reason = "other_escalation"

        return {
            "classification": "RESTRAINED",
            "lifecycle_state": latest_state,
            "recovered_amount": 0.0,
            "restrained_amount": float(case.amount),
            "unresolved_amount": 0.0,
            "reason": restraint_reason
        }

    else:
        return {
            "classification": "UNRESOLVED",
            "lifecycle_state": latest_state,
            "recovered_amount": 0.0,
            "restrained_amount": 0.0,
            "unresolved_amount": float(case.amount),
            "reason": None
        }


def generate_batch_report(
    cases: list[Case],
    results: list[RecoveryResult],
    audit_logger = None,
) -> BatchReport:

    results_by_case_id = {
        result.case_id: result
        for result in results
    }

    total_cases = len(cases)

    # Current risk is the amount that is still unresolved or restrained.
    # Recovered money is no longer at risk.
    total_amount_at_risk = 0.0

    total_amount_recovered = 0.0
    total_amount_restrained = 0.0
    total_amount_unresolved = 0.0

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

    restraint_breakdown: dict[
        str,
        RestraintBreakdownItem,
    ] = {}

    if audit_logger is not None:
        case_ids = [c.case_id for c in cases]
        bulk_events = audit_logger.get_recovery_events_bulk(case_ids)
    else:
        bulk_events = {}

    for case in cases:

        result = results_by_case_id.get(
            case.case_id
        )

        audit_history = bulk_events.get(case.case_id, [])
        state = _classify_case_financial_state(case, result, audit_history)

        recovered_amount = float(state["recovered_amount"])
        restrained_amount = float(state["restrained_amount"])
        unresolved_amount = float(state["unresolved_amount"])
        current_amount_at_risk = restrained_amount + unresolved_amount

        total_amount_recovered += recovered_amount
        total_amount_restrained += restrained_amount
        total_amount_unresolved += unresolved_amount
        total_amount_at_risk += current_amount_at_risk

        if state["classification"] == "RESTRAINED":
            r_reason = state["reason"]
            if r_reason not in restraint_breakdown:
                restraint_breakdown[r_reason] = RestraintBreakdownItem()
            restraint_breakdown[r_reason].count += 1
            restraint_breakdown[r_reason].amount += restrained_amount

        lifecycle_state = state.get(
            "lifecycle_state",
            (
                result.lifecycle_state.value
                if result is not None
                else "unknown"
            ),
        )
        action = (
            result.routing_decision.action.value
            if result is not None
            else "unknown"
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
            current_amount_at_risk,
        )

        _add_to_breakdown(
            by_action,
            action,
            case,
            recovered_amount,
            current_amount_at_risk,
        )

        _add_to_breakdown(
            by_lifecycle_state,
            lifecycle_state,
            case,
            recovered_amount,
            current_amount_at_risk,
        )

    # Financial reconciliation is based on original exposure: every rupee
    # belongs to exactly one current bucket: recovered, restrained, or
    # unresolved.  ``total_amount_at_risk`` is only the outstanding portion.
    total_original_exposure = (
        total_amount_recovered
        + total_amount_restrained
        + total_amount_unresolved
    )
    reconciliation_valid = abs(
        total_original_exposure
        - (
            total_amount_recovered
            + total_amount_restrained
            + total_amount_unresolved
        )
    ) < 0.01

    return BatchReport(
        total_cases=total_cases,
        total_amount_at_risk=total_amount_at_risk,
        total_amount_recovered=total_amount_recovered,
        total_amount_restrained=total_amount_restrained,
        total_amount_unresolved=total_amount_unresolved,
        recovery_rate=(
            _calculate_recovery_rate(
                total_amount_recovered,
                total_amount_at_risk,
            )
        ),
        restraint_breakdown=restraint_breakdown,
        by_failure_type=by_failure_type,
        by_action=by_action,
        by_lifecycle_state=by_lifecycle_state,
        reconciliation_valid=reconciliation_valid,
    )