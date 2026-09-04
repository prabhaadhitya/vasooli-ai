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


def create_case(case_id: str, amount: float) -> Case:
    return Case(
        case_id=case_id,
        source="synthetic",
        amount=amount,
        customer_reference=f"CUST-{case_id}",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def create_result(
    case: Case,
    lifecycle_state: RecoveryLifecycleState,
    recovered_amount: float = None,
) -> RecoveryResult:
    execution_result = None
    if recovered_amount is not None:
        execution_result = {"status": "paid", "amount": recovered_amount}

    decision = RoutingDecision(
        case_id=case.case_id,
        failure_type=case.failure_type,
        action=RecoveryAction.VOICE_WITH_SMS_LINK,
        rule_triggered="test",
        reason="test",
    )
    return RecoveryResult(
        case_id=case.case_id,
        lifecycle_state=lifecycle_state,
        diagnosis={"failure_type": case.failure_type.value},
        routing_decision=decision,
        execution_result=execution_result,
        escalation_required=(lifecycle_state == RecoveryLifecycleState.ESCALATED),
        reason="test",
    )


class MockAuditLogger:
    def __init__(self, bulk_events):
        self.bulk_events = bulk_events

    def get_recovery_events_bulk(self, case_ids):
        return {c: self.bulk_events.get(c, []) for c in case_ids}


def test_1_never_blocked_unresolved_case():
    case = create_case("C1", 1000)
    result = create_result(case, RecoveryLifecycleState.PAYMENT_PENDING)
    logger = MockAuditLogger({"C1": [{"to_state": "payment_pending", "reason": "moved to pending", "created_at": "2026-09-02T11:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_unresolved == 1000
    assert report.total_amount_restrained == 0
    assert report.total_amount_recovered == 0
    assert report.reconciliation_valid


def test_2_cooldown_restraint():
    case = create_case("C2", 2000)
    result = create_result(case, RecoveryLifecycleState.ESCALATED)
    logger = MockAuditLogger({"C2": [{"to_state": "escalated", "reason": "Outreach cooldown is still active", "created_at": "2026-09-02T12:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 2000
    assert "cooldown_block" in report.restraint_breakdown
    assert report.restraint_breakdown["cooldown_block"].amount == 2000
    assert report.reconciliation_valid


def test_3_high_value_restraint():
    case = create_case("C3", 3000)
    result = create_result(case, RecoveryLifecycleState.ESCALATED)
    logger = MockAuditLogger({"C3": [{"to_state": "escalated", "reason": "Amount exceeds high-value threshold", "created_at": "2026-09-02T13:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 3000
    assert "high_value_threshold" in report.restraint_breakdown
    assert report.restraint_breakdown["high_value_threshold"].amount == 3000
    assert report.reconciliation_valid


def test_4_multiple_historical_restraints():
    case = create_case("C4", 4000)
    result = create_result(case, RecoveryLifecycleState.ESCALATED)
    logger = MockAuditLogger(
        {
            "C4": [
                {"to_state": "escalated", "reason": "Outreach cooldown is still active", "created_at": "2026-09-02T14:00:00"},
                {"to_state": "escalated", "reason": "Amount exceeds high-value threshold", "created_at": "2026-09-02T15:00:00"},
            ]
        }
    )

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 4000
    assert "high_value_threshold" in report.restraint_breakdown
    assert report.restraint_breakdown["high_value_threshold"].amount == 4000
    assert report.restraint_breakdown["high_value_threshold"].count == 1
    assert report.reconciliation_valid


def test_5_restrained_then_recovered():
    case = create_case("C5", 5000)
    result = create_result(case, RecoveryLifecycleState.RECOVERED, recovered_amount=5000)
    logger = MockAuditLogger(
        {
            "C5": [
                {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T16:00:00"},
                {"to_state": "payment_verification", "reason": "verifying", "created_at": "2026-09-02T17:00:00"},
                {"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T18:00:00"},
            ]
        }
    )

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_recovered == 5000
    assert report.total_amount_restrained == 0
    assert report.reconciliation_valid


def test_6_restrained_then_unresolved():
    case = create_case("C6", 6000)
    result = create_result(case, RecoveryLifecycleState.PAYMENT_PENDING)
    logger = MockAuditLogger(
        {
            "C6": [
                {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T19:00:00"},
                {"to_state": "payment_pending", "reason": "manual link", "created_at": "2026-09-02T20:00:00"},
            ]
        }
    )

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_unresolved == 6000
    assert report.total_amount_restrained == 0
    assert report.reconciliation_valid


def test_7_customer_dispute():
    case = create_case("C7", 7000)
    result = create_result(case, RecoveryLifecycleState.DISPUTED)
    logger = MockAuditLogger({"C7": [{"to_state": "disputed", "reason": "dispute", "created_at": "2026-09-02T21:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 7000
    assert "dispute_halt" in report.restraint_breakdown
    assert report.reconciliation_valid


def test_8_customer_decline():
    case = create_case("C8", 8000)
    result = create_result(case, RecoveryLifecycleState.CUSTOMER_DECLINED)
    logger = MockAuditLogger({"C8": [{"to_state": "customer_declined", "reason": "declined", "created_at": "2026-09-02T22:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 8000
    assert "customer_decline_halt" in report.restraint_breakdown
    assert report.reconciliation_valid


def test_9_duplicate_events():
    case = create_case("C9", 9000)
    result = create_result(case, RecoveryLifecycleState.ESCALATED)
    logger = MockAuditLogger(
        {
            "C9": [
                {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T23:00:00"},
                {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T24:00:00"},
            ]
        }
    )

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 9000
    assert report.restraint_breakdown["cooldown_block"].count == 1
    assert report.reconciliation_valid


def test_10_zero_amount():
    case = Case.model_construct(
        case_id="C10",
        source="synthetic",
        amount=0.0,
        customer_reference="CUST-C10",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )
    result = create_result(case, RecoveryLifecycleState.ESCALATED)
    logger = MockAuditLogger({"C10": [{"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T25:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_restrained == 0
    assert report.reconciliation_valid


def test_11_partial_recovery():
    case = create_case("C11", 10000)
    result = create_result(case, RecoveryLifecycleState.RECOVERED, recovered_amount=6000)
    logger = MockAuditLogger({"C11": [{"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T26:00:00"}]})

    report = generate_batch_report([case], [result], audit_logger=logger)
    assert report.total_amount_recovered == 6000
    assert report.total_amount_restrained == 0
    assert report.total_amount_unresolved == 4000
    assert report.reconciliation_valid


def test_12_full_batch_reconciliation():
    cases = [
        create_case("C1", 1000),
        create_case("C2", 2000),
        create_case("C5", 5000),
        create_case("C11", 10000),
    ]
    results = [
        create_result(cases[0], RecoveryLifecycleState.PAYMENT_PENDING),
        create_result(cases[1], RecoveryLifecycleState.ESCALATED),
        create_result(cases[2], RecoveryLifecycleState.RECOVERED, 5000),
        create_result(cases[3], RecoveryLifecycleState.RECOVERED, 6000),
    ]
    logger = MockAuditLogger(
        {
            "C1": [{"to_state": "payment_pending", "reason": "", "created_at": "2026-09-02T27:00:00"}],
            "C2": [{"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T28:00:00"}],
            "C5": [
                {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T29:00:00"},
                {"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T30:00:00"},
            ],
            "C11": [{"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T31:00:00"}],
        }
    )

    report = generate_batch_report(cases, results, audit_logger=logger)
    assert report.total_amount_at_risk == 18000
    assert report.total_amount_recovered == 11000
    assert report.total_amount_restrained == 2000
    assert report.total_amount_unresolved == 5000
    assert report.reconciliation_valid


def test_13_ordering_regression():
    case1 = Case.model_construct(
        case_id="C13A",
        source="synthetic",
        amount=5000.0,
        customer_reference="CUST-C13A",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )
    result1 = create_result(case1, RecoveryLifecycleState.RECOVERED, recovered_amount=5000.0)
    
    # Event A (Older time, higher array index / ID) vs Event B (Newer time, lower array index / ID)
    events_c13a = [
        # Event B (Newer time, lower ID theoretically)
        {"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T12:00:00"},
        # Event A (Older time, higher ID theoretically due to out of order DB insert)
        {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T11:00:00"},
    ]

    case2 = Case.model_construct(
        case_id="C13B",
        source="synthetic",
        amount=5000.0,
        customer_reference="CUST-C13B",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )
    result2 = create_result(case2, RecoveryLifecycleState.ESCALATED)
    
    # Inverse: Older event RECOVERED, newer event ESCALATED
    events_c13b = [
        {"to_state": "escalated", "reason": "cooldown", "created_at": "2026-09-02T13:00:00"},
        {"to_state": "recovered", "reason": "paid", "created_at": "2026-09-02T12:00:00"},
    ]

    logger = MockAuditLogger({
        "C13A": events_c13a,
        "C13B": events_c13b,
    })

    report = generate_batch_report([case1, case2], [result1, result2], audit_logger=logger)
    
    # Case C13A should be RECOVERED (5000 recovered, 0 restrained)
    # Case C13B should be RESTRAINED (0 recovered, 5000 restrained)
    
    assert report.total_amount_recovered == 5000.0
    assert report.total_amount_restrained == 5000.0
    assert report.total_amount_unresolved == 0.0
    assert report.reconciliation_valid
