from fastapi.testclient import TestClient
from app.main import app
from app.models.case import Case, FailureType, RetryRecord
from app.orchestration.recovery_orchestrator import RecoveryResult
from app.models.routing import RoutingDecision, RecoveryAction
from app.models.diagnosis import DiagnosisResult
from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
from app.reporting.batch_report import BatchReport
from app.config import settings
# pyrefly: ignore [missing-import]
import pytest
from unittest.mock import patch
from app.api.state import batch_result_store

client = TestClient(app)

@pytest.fixture
def mock_batch_store():
    # Setup batch
    cases = []
    results = []
    
    # Case A: Historical high-value block (Amount 8000). Proposed threshold 10000 -> flip to ALLOW.
    case_a = Case(case_id="case_A", amount=8000, failure_type=FailureType.MANDATE_FAILURE, retry_history=RetryRecord(count=0), source="test", customer_reference="test", timestamp="2023-01-01T00:00:00Z")
    res_a = RecoveryResult(
        case_id="case_A",
        lifecycle_state=RecoveryLifecycleState.ESCALATED,
        diagnosis=DiagnosisResult(case_id="case_A", failure_type=FailureType.MANDATE_FAILURE, urgency_score=50, value_score=50, reasoning=""),
        routing_decision=RoutingDecision(case_id="case_A", failure_type=FailureType.MANDATE_FAILURE, action=RecoveryAction.VOICE_WITH_SMS_LINK, rule_triggered="high_value_human_review", reason=""),
        execution_result=None,
        escalation_required=True,
        reason=""
    )
    
    # Case B: Exceeds retry limit, amount 8000. Proposed threshold 10000 -> NOT a flip (retry bypassed).
    case_b = Case(case_id="case_B", amount=8000, failure_type=FailureType.MANDATE_FAILURE, retry_history=RetryRecord(count=settings.max_retry_attempts), source="test", customer_reference="test", timestamp="2023-01-01T00:00:00Z")
    res_b = RecoveryResult(
        case_id="case_B",
        lifecycle_state=RecoveryLifecycleState.RECOVERY_PLANNED,
        diagnosis=DiagnosisResult(case_id="case_B", failure_type=FailureType.MANDATE_FAILURE, urgency_score=50, value_score=50, reasoning=""),
        routing_decision=RoutingDecision(case_id="case_B", failure_type=FailureType.MANDATE_FAILURE, action=RecoveryAction.VOICE_WITH_SMS_LINK, rule_triggered="retry_limit_reached", reason=""),
        execution_result=None,
        escalation_required=False,
        reason=""
    )

    # Case C: Low amount, non-high-value. Amount 3000. Proposed 10000 -> no flip.
    case_c = Case(case_id="case_C", amount=3000, failure_type=FailureType.MANDATE_FAILURE, retry_history=RetryRecord(count=0), source="test", customer_reference="test", timestamp="2023-01-01T00:00:00Z")
    res_c = RecoveryResult(
        case_id="case_C",
        lifecycle_state=RecoveryLifecycleState.RECOVERY_PLANNED,
        diagnosis=DiagnosisResult(case_id="case_C", failure_type=FailureType.MANDATE_FAILURE, urgency_score=50, value_score=50, reasoning=""),
        routing_decision=RoutingDecision(case_id="case_C", failure_type=FailureType.MANDATE_FAILURE, action=RecoveryAction.VOICE_WITH_SMS_LINK, rule_triggered="default_voice_with_sms_link", reason=""),
        execution_result=None,
        escalation_required=False,
        reason=""
    )

    # Case D: Amount 4500, historically allowed. Proposed 4000 -> flip to RESTRAINED.
    case_d = Case(case_id="case_D", amount=4500, failure_type=FailureType.MANDATE_FAILURE, retry_history=RetryRecord(count=0), source="test", customer_reference="test", timestamp="2023-01-01T00:00:00Z")
    res_d = RecoveryResult(
        case_id="case_D",
        lifecycle_state=RecoveryLifecycleState.RECOVERY_PLANNED,
        diagnosis=DiagnosisResult(case_id="case_D", failure_type=FailureType.MANDATE_FAILURE, urgency_score=50, value_score=50, reasoning=""),
        routing_decision=RoutingDecision(case_id="case_D", failure_type=FailureType.MANDATE_FAILURE, action=RecoveryAction.VOICE_WITH_SMS_LINK, rule_triggered="default_voice_with_sms_link", reason=""),
        execution_result=None,
        escalation_required=False,
        reason=""
    )

    # Case E: Systemic halt. Should not flip to high-value block even if amount is high. Amount 12000.
    case_e = Case(case_id="case_E", amount=12000, failure_type=FailureType.MANDATE_FAILURE, retry_history=RetryRecord(count=0), source="test", customer_reference="test", timestamp="2023-01-01T00:00:00Z")
    res_e = RecoveryResult(
        case_id="case_E",
        lifecycle_state=RecoveryLifecycleState.ESCALATED,
        diagnosis=DiagnosisResult(case_id="case_E", failure_type=FailureType.MANDATE_FAILURE, urgency_score=50, value_score=50, reasoning=""),
        routing_decision=RoutingDecision(case_id="case_E", failure_type=FailureType.MANDATE_FAILURE, action=RecoveryAction.VOICE_WITH_SMS_LINK, rule_triggered="systemic_circuit_breaker_halt", reason=""),
        execution_result=None,
        escalation_required=True,
        reason="systemic_circuit_breaker_halt"
    )

    # Historical Restrained: Case A (8000) + Case E (12000) = 20000
    # Historical Unresolved: Case B (8000) + Case C (3000) + Case D (4500) = 15500
    # Historical Recovered: 0
    mock_report = BatchReport(
        total_cases=5,
        total_amount_at_risk=35500.0,
        total_amount_restrained=20000.0,
        total_amount_unresolved=15500.0,
        total_amount_recovered=0.0,
        recovery_rate=0.0
    )

    batch_result = {
        "batch_id": "test_batch",
        "timestamp": "2023-01-01T00:00:00Z",
        "cases": [case_a, case_b, case_c, case_d, case_e],
        "results": [res_a, res_b, res_c, res_d, res_e],
        "report": mock_report
    }
    batch_result_store.set_result(batch_result)
    
    yield
    
    batch_result_store.set_result(None)


def test_guardrail_backtest_raise_threshold(mock_batch_store):
    # original settings threshold usually 5000
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 10000})
    assert res.status_code == 200
    data = res.json()
    
    # Case A: Amount 8000. historically blocked. Proposed 10000 -> flip to allowed.
    assert "case_A" in data["flipped_to_allowed"]
    
    # Case B: Retry bypassed, historically NOT blocked by threshold. Proposed 10000 -> no flip.
    assert "case_B" not in data["flipped_to_allowed"]
    assert "case_B" not in data["flipped_to_restrained"]

    # Case C: Amount 3000, allowed. Proposed 10000 -> no flip.
    assert "case_C" not in data["flipped_to_restrained"]
    assert "case_C" not in data["flipped_to_allowed"]
    
    # Case D: Amount 4500, historically allowed. Proposed 10000 -> no flip.
    assert "case_D" not in data["flipped_to_restrained"]
    
    # Case E: Systemic halt.
    assert "case_E" not in data["flipped_to_allowed"]
    
    assert data["flipped_to_allowed_amount"] == 8000
    assert data["flipped_to_restrained_amount"] == 0

def test_guardrail_backtest_lower_threshold(mock_batch_store):
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 4000})
    assert res.status_code == 200
    data = res.json()
    
    # Case D (Amount 4500) was allowed historically. Now > 4000 -> flip to restrained.
    assert "case_D" in data["flipped_to_restrained"]
    
    # Case A (Amount 8000) was historically blocked. Now > 4000 -> still blocked (no flip).
    assert "case_A" not in data["flipped_to_allowed"]
    assert "case_A" not in data["flipped_to_restrained"]
    
    # Case E (Amount 12000) systemic halt (escalated). Proposed > 4000, but it was ALREADY blocked.
    assert "case_E" not in data["flipped_to_restrained"]

def test_guardrail_backtest_unchanged_threshold(mock_batch_store):
    # Assuming baseline threshold around 5000 based on Case A/D
    # Let's say we set it to 5000. Case A (8000) blocked, Case D (4500) allowed.
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 5000})
    assert res.status_code == 200
    data = res.json()
    
    assert len(data["flipped_to_restrained"]) == 0
    assert len(data["flipped_to_allowed"]) == 0

def test_guardrail_backtest_financial_deltas(mock_batch_store):
    # Set threshold to 10000 (Case A flips to allowed, others don't flip)
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 10000})
    assert res.status_code == 200
    data = res.json()
    
    fi = data["financial_impact"]
    # Case A (8000), B (8000), C (3000), D (4500), E (12000)
    # Total at risk = 35500
    assert fi["total_amount_at_risk"] == 35500
    
    # Historical Restrained: Case A (8000, high value) + Case E (12000, systemic). Total 20000.
    # Simulated Restrained: hist(20000) - flipped_to_allowed(8000, case A) + flipped_to_restrained(0) = 12000.
    assert fi["total_amount_restrained"] == 12000
    
    # Historical Unresolved: Case B (8000), Case C (3000), Case D (4500). Total 15500.
    # Simulated Unresolved: hist(15500) + flipped_to_allowed(8000) - flipped_to_restrained(0) = 23500.
    assert fi["total_amount_unresolved"] == 23500
    
    assert data["reconciliation_valid"] is True

def test_guardrail_backtest_invalid_inputs(mock_batch_store):
    # Negative
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": -100})
    assert res.status_code == 422
    
    # Missing
    res = client.post("/api/guardrails/backtest", json={})
    assert res.status_code == 422

def test_guardrail_backtest_empty_batch():
    batch_result_store.set_result(None)
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 10000})
    assert res.status_code == 404

def test_guardrail_backtest_no_side_effects(mock_batch_store):
    original_threshold = settings.high_value_threshold
    
    client.post("/api/guardrails/backtest", json={"high_value_threshold": 999999})
    
    # Ensure live config did not change
    assert settings.high_value_threshold == original_threshold
    
    # Ensure cases are not modified
    res = client.get("/api/cases/case_A")
    assert res.status_code == 200
    assert res.json()["lifecycle_state"] == "ESCALATED" # Original state

@patch("app.api.routes.generate_batch_report")
def test_guardrail_backtest_does_not_call_generate_batch_report(mock_generate_report, mock_batch_store):
    mock_generate_report.side_effect = Exception("generate_batch_report should not be called!")
    
    res = client.post("/api/guardrails/backtest", json={"high_value_threshold": 10000})
    assert res.status_code == 200
    assert not mock_generate_report.called
