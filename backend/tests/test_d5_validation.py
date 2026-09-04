# pyrefly: ignore [missing-import]
import pytest
from datetime import datetime
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.models.case import Case, FailureType, RetryRecord
from app.agents.execution import ExecutionResult
from app.pipeline import VasooliPipeline
from app.main import app
from app.config import settings
from app.api.state import batch_result_store

client = TestClient(app)

class MockDetectionAgent:
    def __init__(self, cases):
        self.cases = cases
    def detect(self):
        return self.cases

class MockDiagnosisAgent:
    def diagnose(self, case: Case):
        from app.models.diagnosis import DiagnosisResult
        return DiagnosisResult(
            case_id=case.case_id,
            failure_type=case.failure_type or FailureType.SOFT_DECLINE,
            urgency_score=80,
            value_score=80,
            reasoning="Mocked reasoning"
        )

class MockExecutionAgent:
    def execute(self, case, decision, customer_consented=False):
        return ExecutionResult(
            case_id=case.case_id,
            action="sms_nudge",
            status="success",
            message="Mocked success",
            reference="mocked"
        )

@pytest.fixture
def run_d5_batch(tmp_path):
    cases = []
    
    # A. Systemic Correlated Cohort (6 cases, threshold is 5)
    for i in range(1, 7):
        cases.append(Case(
            case_id=f"sys_case_{i}",
            source="razorpay",
            amount=2000,
            customer_reference=f"cust_{i}",
            customer_phone=f"+91987654321{i}",
            failure_type=FailureType.SOFT_DECLINE,
            timestamp=datetime.now(),
            retry_history=RetryRecord(count=0)
        ))
        
    # B. Unrelated cohort (2 cases)
    for i in range(1, 3):
        cases.append(Case(
            case_id=f"unrelated_case_{i}",
            source="razorpay",
            amount=1500,
            customer_reference=f"ucust_{i}",
            customer_phone=f"+91987654322{i}",
            failure_type=FailureType.HARD_DECLINE,
            timestamp=datetime.now(),
            retry_history=RetryRecord(count=0)
        ))
        
    # C. High-value case (> 10000, retry < 3)
    cases.append(Case(
        case_id="high_value_case_1",
        source="razorpay",
        amount=15000,
        customer_reference="hv_cust_1",
        customer_phone="+919876543231",
        failure_type=FailureType.HARD_DECLINE,
        timestamp=datetime.now(),
        retry_history=RetryRecord(count=0)
    ))
    
    # D. Normal allowed case
    cases.append(Case(
        case_id="normal_case_1",
        source="razorpay",
        amount=5000,
        customer_reference="norm_cust_1",
        customer_phone="+919876543241",
        failure_type=FailureType.MANDATE_FAILURE,
        timestamp=datetime.now(),
        retry_history=RetryRecord(count=0)
    ))
    
    # E. Retry-limit case (limit 3, retry 4)
    cases.append(Case(
        case_id="retry_limit_case_1",
        source="razorpay",
        amount=25000, 
        customer_reference="retry_cust_1",
        customer_phone="+919876543251",
        failure_type=FailureType.CHECKOUT_ABANDONMENT,
        timestamp=datetime.now(),
        retry_history=RetryRecord(count=4)
    ))

    # Reset any existing audit db entries or create new in-memory pipeline
    # Instead of replacing DB, we just run the pipeline.
    pipeline = VasooliPipeline()
    pipeline.detection_agent = MockDetectionAgent(cases)
    pipeline.diagnosis_agent = MockDiagnosisAgent()
    pipeline.recovery_orchestrator.diagnosis_agent = pipeline.diagnosis_agent
    pipeline.recovery_orchestrator.execution_agent = MockExecutionAgent()
    
    # Clear audit logger to ensure clean slate for circuit breaker tests
    pipeline.audit_logger.diagnoses = []
    
    # Use a temporary database for the audit storage
    from app.audit.storage import AuditStorage
    from app.audit.logger import AuditLogger
    
    db_path = tmp_path / "test_d5_audit.db"
    pipeline.audit_storage = AuditStorage(db_path)
    pipeline.audit_logger = AuditLogger(pipeline.audit_storage)
    pipeline.circuit_breaker.audit_logger = pipeline.audit_logger
    pipeline.recovery_orchestrator.audit_logger = pipeline.audit_logger

    result = pipeline.run()
    batch_result_store.set_result(result)
    
    # Cleanup will be handled by pytest, but we should clear batch_result_store
    yield result
    
    batch_result_store.set_result(None)

def test_d5_validation_reconciliation_circuit_breaker_and_backtest(run_d5_batch, tmp_path):
    batch = run_d5_batch
    report = batch["report"]
    cases = batch["cases"]
    results_map = {r.case_id: r for r in batch["results"]}
    
    total_amount = sum(c.amount for c in cases)
    
    # 1. Reconciliation validation
    assert abs(total_amount - report.total_amount_at_risk) < 0.01
    assert abs(report.total_amount_at_risk - (report.total_amount_recovered + report.total_amount_restrained + report.total_amount_unresolved)) < 0.01
    assert report.reconciliation_valid is True

    # 2. Circuit-breaker validation
    # Cases 1 to 4 should be normal/escalated for other reasons, but let's check Case 6
    # Circuit breaker threshold is 5.
    sys_results = [results_map[f"sys_case_{i}"] for i in range(1, 7)]
    # First few should pass CB
    assert sys_results[0].reason != "systemic_circuit_breaker_halt"
    # Case 6 should be halted
    assert sys_results[5].reason == "systemic_circuit_breaker_halt"
    assert sys_results[5].lifecycle_state.value == "escalated"
    
    # Unrelated cohort isolation
    unrelated_result = results_map["unrelated_case_1"]
    assert unrelated_result.reason != "systemic_circuit_breaker_halt"
    
    # Dashboard visibility validation (Metrics API)
    res = client.get("/api/metrics")
    assert res.status_code == 200
    metrics_data = res.json()
    
    assert "systemic_circuit_breaker_halt" in metrics_data["restraint_breakdown"]
    assert metrics_data["restraint_breakdown"]["systemic_circuit_breaker_halt"]["count"] > 0
    assert metrics_data["restraint_breakdown"]["systemic_circuit_breaker_halt"]["amount"] >= 2000

    # 3. Side effect verification preparation
    original_threshold = settings.high_value_threshold
    assert original_threshold == 10000
    
    import copy
    import sqlite3
    
    original_batch = batch_result_store.get_result()
    original_report_dump = copy.deepcopy(original_batch["report"].model_dump())
    
    db_path = tmp_path / "test_d5_audit.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM audit_logs")
    original_audit_count = cursor.fetchone()[0]
    
    target_result_before = next(r for r in original_batch["results"] if r.case_id == "high_value_case_1")
    target_lifecycle_before = target_result_before.lifecycle_state.value
    target_reason_before = target_result_before.reason

    # 4. Backtest validation

    # Scenario 1: Raise threshold to 20000 (releases high_value_case_1 which is 15000)
    res_raise = client.post("/api/guardrails/backtest", json={"high_value_threshold": 20000})
    assert res_raise.status_code == 200
    data_raise = res_raise.json()
    flipped_allowed = data_raise["flipped_to_allowed"]
    assert "high_value_case_1" in flipped_allowed
    # Retry limit case (25000) is > 20000, but it was historically blocked by retry limit, so it shouldn't flip
    assert "retry_limit_case_1" not in flipped_allowed
    # Systemic halted cases shouldn't flip
    assert "sys_case_6" not in flipped_allowed
    assert data_raise["reconciliation_valid"] is True

    # Scenario 2: Lower threshold to 4000 (restrains normal_case_1 which is 5000)
    res_lower = client.post("/api/guardrails/backtest", json={"high_value_threshold": 4000})
    assert res_lower.status_code == 200
    data_lower = res_lower.json()
    flipped_restrained = data_lower["flipped_to_restrained"]
    assert "normal_case_1" in flipped_restrained
    assert data_lower["reconciliation_valid"] is True

    # Scenario 3: Unchanged threshold (10000)
    res_unchanged = client.post("/api/guardrails/backtest", json={"high_value_threshold": 10000})
    assert res_unchanged.status_code == 200
    data_unchanged = res_unchanged.json()
    assert len(data_unchanged["flipped_to_allowed"]) == 0
    assert len(data_unchanged["flipped_to_restrained"]) == 0

    # 5. Side effect verification execution
    assert settings.high_value_threshold == original_threshold
    
    # Verify audit/database row count unchanged
    cursor.execute("SELECT COUNT(*) FROM audit_logs")
    after_audit_count = cursor.fetchone()[0]
    assert after_audit_count == original_audit_count
    conn.close()
    
    # Verify completed batch unchanged
    current_batch = batch_result_store.get_result()
    assert current_batch["report"].model_dump() == original_report_dump
    assert len(current_batch["cases"]) == len(original_batch["cases"])
    
    # Verify specific Case/RecoveryResult lifecycle state unchanged
    target_result_after = next(r for r in current_batch["results"] if r.case_id == "high_value_case_1")
    assert target_result_after.lifecycle_state.value == target_lifecycle_before
    assert target_result_after.reason == target_reason_before
    
    # Verify cases not modified in live API state (via a GET /cases)
    res_case = client.get("/api/cases/high_value_case_1")
    if res_case.status_code == 200:
        assert res_case.json()["lifecycle_state"] == "ESCALATED" # Still escalated in live config
