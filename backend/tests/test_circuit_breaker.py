# pyrefly: ignore [missing-import]
import pytest
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

from app.models.case import Case, FailureType
from app.models.diagnosis import DiagnosisResult
from app.agents.circuit_breaker import SystemicCircuitBreaker, CircuitBreakerResult
from app.orchestration.recovery_orchestrator import RecoveryOrchestrator
from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
from app.audit.storage import AuditStorage


@pytest.fixture
def mock_audit_logger():
    logger = MagicMock()
    logger.get_recent_diagnosis_count.return_value = 0
    return logger


@pytest.fixture
def circuit_breaker(mock_audit_logger):
    return SystemicCircuitBreaker(audit_logger=mock_audit_logger)


@pytest.fixture
def mock_case():
    return Case(
        case_id="case_123",
        source="razorpay",
        amount=5000,
        customer_reference="cust_123",
        customer_phone="+919876543210",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


@pytest.fixture
def mock_diagnosis():
    return DiagnosisResult(
        case_id="case_123",
        failure_type=FailureType.SOFT_DECLINE,
        urgency_score=80,
        value_score=80,
        reasoning="Test reasoning",
    )


def test_1_normal_operation(
    circuit_breaker, mock_audit_logger, mock_case, mock_diagnosis
):
    mock_audit_logger.get_recent_diagnosis_count.return_value = 2

    with patch("app.config.settings.circuit_breaker_threshold", 5):
        result = circuit_breaker.check(mock_case, mock_diagnosis)

    assert result.halted is False
    assert result.reason == ""


def test_2_threshold_boundary(
    circuit_breaker, mock_audit_logger, mock_case, mock_diagnosis
):
    # Threshold is 5. Historical count is 4. Current case makes 5.
    mock_audit_logger.get_recent_diagnosis_count.return_value = 4

    with patch("app.config.settings.circuit_breaker_threshold", 5):
        result = circuit_breaker.check(mock_case, mock_diagnosis)

    assert result.halted is True
    assert result.reason == "systemic_circuit_breaker_halt"


def test_3_below_threshold(
    circuit_breaker, mock_audit_logger, mock_case, mock_diagnosis
):
    # Threshold is 5. Historical is 3. Total 4.
    mock_audit_logger.get_recent_diagnosis_count.return_value = 3

    with patch("app.config.settings.circuit_breaker_threshold", 5):
        result = circuit_breaker.check(mock_case, mock_diagnosis)

    assert result.halted is False


def test_4_failure_type_isolation(
    circuit_breaker, mock_audit_logger, mock_case, mock_diagnosis
):
    def mock_get_count(failure_type, window_minutes):
        if failure_type == FailureType.SOFT_DECLINE.value:
            return 5
        return 0

    mock_audit_logger.get_recent_diagnosis_count.side_effect = mock_get_count

    with patch("app.config.settings.circuit_breaker_threshold", 5):
        # Soft decline is open
        result1 = circuit_breaker.check(mock_case, mock_diagnosis)
        assert result1.halted is True

        # Hard decline should be closed
        mock_diagnosis_hard = DiagnosisResult(
            case_id="case_123",
            failure_type=FailureType.HARD_DECLINE,
            urgency_score=80,
            value_score=80,
            reasoning="Test",
        )
        result2 = circuit_breaker.check(mock_case, mock_diagnosis_hard)
        assert result2.halted is False


def test_5_6_rolling_window_semantics():
    # Use a temporary file database to persist across _connect calls
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
        
    try:
        storage = AuditStorage(db_path)

        with storage._connect() as conn:
            cursor = conn.cursor()
            now = datetime.now()

            # Case A: 3 historical matching cases inside window
            time_inside = (now - timedelta(minutes=5)).isoformat()
            for i in range(3):
                cursor.execute(
                    "INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)",
                    (f"c_in_{i}", "soft_decline", time_inside),
                )

            # 1 matching case outside the window
            time_outside = (now - timedelta(minutes=20)).isoformat()
            cursor.execute(
                "INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)",
                ("c_out_1", "soft_decline", time_outside),
            )

            conn.commit()

        # Window of 15 minutes should only see the 3 recent ones
        count_15m = storage.get_recent_diagnosis_count("soft_decline", window_minutes=15)
        assert count_15m == 3
        
        # Test Case A behavior: 3 historical + 1 current = 4 < threshold(5) -> CLOSED
        cb_logger = MagicMock()
        cb_logger.get_recent_diagnosis_count.return_value = count_15m
        cb_a = SystemicCircuitBreaker(audit_logger=cb_logger)
        
        mock_diagnosis_a = DiagnosisResult(
            case_id="current_a",
            failure_type=FailureType.SOFT_DECLINE,
            urgency_score=80,
            value_score=80,
            reasoning="Test reasoning",
        )
        mock_case_a = Case(
            case_id="current_a",
            source="razorpay",
            amount=5000,
            customer_reference="cust_a",
            customer_phone="+919876543210",
            failure_type=FailureType.SOFT_DECLINE,
            timestamp=datetime.now(),
        )
        
        with patch("app.config.settings.circuit_breaker_threshold", 5), patch("app.config.settings.circuit_breaker_window_minutes", 15):
            res_a = cb_a.check(mock_case_a, mock_diagnosis_a)
            assert res_a.halted is False
            
        # Add one more inside the window for Case B
        with storage._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)",
                ("c_in_4", "soft_decline", time_inside),
            )
            conn.commit()
            
        count_case_b = storage.get_recent_diagnosis_count("soft_decline", window_minutes=15)
        assert count_case_b == 4
        
        cb_logger.get_recent_diagnosis_count.return_value = count_case_b
        
        # Test Case B behavior: 4 historical + 1 current = 5 >= threshold(5) -> OPEN
        with patch("app.config.settings.circuit_breaker_threshold", 5), patch("app.config.settings.circuit_breaker_window_minutes", 15):
            res_b = cb_a.check(mock_case_a, mock_diagnosis_a)
            assert res_b.halted is True
            assert res_b.reason == "systemic_circuit_breaker_halt"
            
    finally:
        try:
            if os.path.exists(db_path):
                os.remove(db_path)
        except PermissionError:
            pass


def test_duplicate_record_regression():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        db_path = tmp.name
        
    try:
        storage = AuditStorage(db_path)

        with storage._connect() as conn:
            cursor = conn.cursor()
            now = datetime.now()
            time_inside = (now - timedelta(minutes=5)).isoformat()

            # Case A -> 2 duplicate diagnosis records
            cursor.execute("INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)", ("case_A", "soft_decline", time_inside))
            cursor.execute("INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)", ("case_A", "soft_decline", time_inside))
            
            # Case B -> 1 diagnosis record
            cursor.execute("INSERT INTO audit_logs (case_id, diagnosis_result, detected_at) VALUES (?, ?, ?)", ("case_B", "soft_decline", time_inside))
            
            conn.commit()

        # Historical unique cases should be 2 (A + B = 2)
        count = storage.get_recent_diagnosis_count("soft_decline", window_minutes=15)
        assert count == 2
        
        # Threshold = 3. 2 historical + 1 current = 3 -> OPEN
        cb_logger = MagicMock()
        cb_logger.get_recent_diagnosis_count.return_value = count
        cb = SystemicCircuitBreaker(audit_logger=cb_logger)
        
        mock_diagnosis_current = DiagnosisResult(
            case_id="current_case",
            failure_type=FailureType.SOFT_DECLINE,
            urgency_score=80,
            value_score=80,
            reasoning="Test reasoning",
        )
        mock_case_current = Case(
            case_id="current_case",
            source="razorpay",
            amount=5000,
            customer_reference="cust_c",
            customer_phone="+919876543210",
            failure_type=FailureType.SOFT_DECLINE,
            timestamp=datetime.now(),
        )
        
        with patch("app.config.settings.circuit_breaker_threshold", 3):
            res = cb.check(mock_case_current, mock_diagnosis_current)
            assert res.halted is True
            assert res.reason == "systemic_circuit_breaker_halt"
            
    finally:
        try:
            if os.path.exists(db_path):
                os.remove(db_path)
        except PermissionError:
            pass


def test_customer_decline_dispute_isolation(circuit_breaker, mock_audit_logger, mock_case):
    # Customer decline/dispute outcomes do not inherently trigger systemic failures unless
    # they are explicitly the failure_type matching the correlation key.
    
    # We prove this by ensuring that the circuit breaker ONLY looks at failure_type,
    # and a distinct state like a customer dispute doesn't have a systemic correlation key.
    
    mock_diagnosis_customer = DiagnosisResult(
        case_id="case_123",
        failure_type=FailureType.MANDATE_FAILURE, # using a valid enum as proxy for unrelated error
        urgency_score=80,
        value_score=80,
        reasoning="Customer explicitly declined to pay",
    )
    
    # 5 soft declines historically, but current is customer_declined
    def mock_get_count(failure_type, window_minutes):
        if failure_type == FailureType.SOFT_DECLINE.value:
            return 5
        return 0

    mock_audit_logger.get_recent_diagnosis_count.side_effect = mock_get_count

    with patch("app.config.settings.circuit_breaker_threshold", 5):
        result = circuit_breaker.check(mock_case, mock_diagnosis_customer)
        assert result.halted is False


def test_database_failure_safety(mock_case, mock_diagnosis):
    cb_logger = MagicMock()
    # Simulate DB failure
    cb_logger.get_recent_diagnosis_count.side_effect = Exception("Database connection lost")
    cb = SystemicCircuitBreaker(audit_logger=cb_logger)
    
    with patch("app.config.settings.circuit_breaker_threshold", 5):
        result = cb.check(mock_case, mock_diagnosis)
        
    assert result.halted is True
    assert result.reason == "systemic_circuit_breaker_unavailable"


def test_systemic_halt_lifecycle(mock_case, mock_diagnosis):
    diag_agent = MagicMock()
    diag_agent.diagnose.return_value = mock_diagnosis

    routing_agent = MagicMock()

    cb = SystemicCircuitBreaker(audit_logger=MagicMock())
    with patch.object(cb, "check") as mock_check:
        mock_check.return_value = CircuitBreakerResult(
            halted=True, reason="systemic_circuit_breaker_halt"
        )

        orchestrator = RecoveryOrchestrator(
            diagnosis_agent=diag_agent,
            routing_agent=routing_agent,
            execution_agent=MagicMock(),
            guardrail_agent=MagicMock(),
            audit_logger=MagicMock(),
            circuit_breaker=cb,
        )

        result = orchestrator.process_case(mock_case)

        # Test 7: Systemic halt lifecycle
        assert result.lifecycle_state == RecoveryLifecycleState.ESCALATED
        assert result.reason == "systemic_circuit_breaker_halt"
        assert result.escalation_required is True

        # Test 8: No routing/execution
        routing_agent.route.assert_not_called()


def test_api_compatibility():
    from app.api.routes import cases, case_detail
    from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
    
    mock_case_obj = Case(
        case_id="case_api_123",
        source="razorpay",
        amount=5000,
        customer_reference="cust_api",
        customer_phone="+919876543210",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )
    
    mock_recovery_result = MagicMock()
    mock_recovery_result.case_id = "case_api_123"
    mock_recovery_result.lifecycle_state = RecoveryLifecycleState.ESCALATED
    mock_recovery_result.reason = "systemic_circuit_breaker_halt"
    
    mock_batch_result = {
        "cases": [mock_case_obj],
        "results": [mock_recovery_result]
    }
    
    with patch("app.api.routes._get_batch_result", return_value=mock_batch_result):
        # GET /cases
        response_list = cases()
        assert len(response_list) == 1
        case_resp = response_list[0]
        
        # Verify existing fields preserved
        assert case_resp["case_id"] == "case_api_123"
        assert case_resp["amount"] == 5000
        
        # Verify new additive fields exposed correctly
        assert case_resp["lifecycle_state"] == "ESCALATED"
        assert case_resp["reason"] == "systemic_circuit_breaker_halt"

    with patch("app.api.routes._get_case", return_value=mock_case_obj), \
         patch("app.api.routes._get_batch_result", return_value=mock_batch_result):
        # GET /cases/{case_id}
        case_detail_resp = case_detail("case_api_123")
        
        assert case_detail_resp["case_id"] == "case_api_123"
        assert case_detail_resp["lifecycle_state"] == "ESCALATED"
        assert case_detail_resp["reason"] == "systemic_circuit_breaker_halt"


def test_configuration(
    circuit_breaker, mock_audit_logger, mock_case, mock_diagnosis
):
    with patch("app.config.settings.circuit_breaker_threshold", 10), patch(
        "app.config.settings.circuit_breaker_window_minutes", 30
    ):
        circuit_breaker.check(mock_case, mock_diagnosis)

        mock_audit_logger.get_recent_diagnosis_count.assert_called_with(
            failure_type=FailureType.SOFT_DECLINE.value,
            window_minutes=30,
        )
