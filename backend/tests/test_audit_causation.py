# pyrefly: ignore [missing-import]
import pytest
import sqlite3
from datetime import datetime
from pathlib import Path
from app.audit.storage import AuditStorage
from app.audit.logger import AuditLogger
from app.audit.verifier import AuditVerifier
from app.models.case import Case, FailureType
from app.models.routing import RecoveryAction
from app.orchestration.recovery_orchestrator import RecoveryOrchestrator
from app.agents.diagnosis import DiagnosisAgent
from app.agents.routing import RoutingAgent
from app.agents.guardrails import GuardrailAgent
from app.agents.execution import ExecutionAgent
from app.agents.circuit_breaker import SystemicCircuitBreaker

class FakeDiagnosisLLM:
    def generate_json(self, prompt, schema):
        return {
            "failure_type": "soft_decline",
            "urgency_score": 70,
            "value_score": 80,
            "reasoning": "Temporary payment failure."
        }

class FakeRazorpayClient:
    def create_payment_link(self, amount, reference_id, description):
        return {"id": "plink_123", "short_url": "https://rzp.io/test"}

@pytest.fixture
def audit_db_path(tmp_path):
    return tmp_path / "causation_test.db"

@pytest.fixture
def audit_logger(audit_db_path):
    storage = AuditStorage(audit_db_path)
    return AuditLogger(storage)

@pytest.fixture
def orchestrator(audit_logger):
    diagnosis_agent = DiagnosisAgent(FakeDiagnosisLLM())
    guardrail_agent = GuardrailAgent()
    routing_agent = RoutingAgent(guardrails=guardrail_agent)
    execution_agent = ExecutionAgent(FakeRazorpayClient())
    return RecoveryOrchestrator(
        diagnosis_agent=diagnosis_agent,
        routing_agent=routing_agent,
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        audit_logger=audit_logger
    )

def create_case(case_id="CASE-CAUSE-001"):
    return Case(
        case_id=case_id,
        source="synthetic",
        amount=1500,
        customer_reference="CUST-001",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now()
    )

def get_logs(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def test_causal_chain_successful_recovery(orchestrator, audit_db_path):
    # Tests A, B, C, F, G
    
    # Run pipeline
    case = create_case("C-SUCCESS")
    planned = orchestrator.process_case(case)
    assert planned.audit_id is not None
    
    orchestrator.execute_recovery(case, planned)
    
    logs = get_logs(audit_db_path)
    # The chain should have: log_diagnosis -> log_routing -> log_action
    
    # 1. log_diagnosis
    diag = logs[0]
    assert diag["diagnosis_result"] is not None
    assert diag["causation_id"] is None  # Root event
    
    # 2. log_routing
    routing = logs[1]
    assert routing["routing_decision"] is not None
    assert routing["causation_id"] == diag["id"] # Test A: Diagnosis -> Routing
    
    # 3. log_action
    action = logs[2]
    assert action["action_taken"] is not None
    assert action["causation_id"] == routing["id"] # Test B: Routing -> Action
    
    # Test C: End-to-end continuous chain
    assert action["causation_id"] == routing["id"]
    assert routing["causation_id"] == diag["id"]
    
    # Test F: No circular causation
    visited = set()
    current_id = action["id"]
    log_map = {log["id"]: log for log in logs}
    while current_id is not None:
        assert current_id not in visited
        visited.add(current_id)
        current_id = log_map[current_id]["causation_id"]
        
    # Test G: Hash integrity
    verifier = AuditVerifier(orchestrator.audit_logger.storage)
    assert verifier.verify().is_valid is True

def test_halted_systemic_case(audit_db_path, audit_logger):
    # Test D
    # Add a circuit breaker
    breaker = SystemicCircuitBreaker(audit_logger=audit_logger)
    
    # Setup orchestrator with circuit breaker
    diagnosis_agent = DiagnosisAgent(FakeDiagnosisLLM())
    guardrail_agent = GuardrailAgent()
    routing_agent = RoutingAgent(guardrails=guardrail_agent)
    execution_agent = ExecutionAgent(FakeRazorpayClient())
    
    orch = RecoveryOrchestrator(
        diagnosis_agent=diagnosis_agent,
        routing_agent=routing_agent,
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        audit_logger=audit_logger,
        circuit_breaker=breaker
    )
    
    import app.config
    old_threshold = app.config.settings.circuit_breaker_threshold
    old_window = app.config.settings.circuit_breaker_window_minutes
    app.config.settings.circuit_breaker_threshold = 0
    app.config.settings.circuit_breaker_window_minutes = 60
    
    try:
        # Trigger breaker first
        orch.process_case(create_case("C-TRIG"))
        
        # Next case should be halted
        halted_case = create_case("C-HALT")
        planned = orch.process_case(halted_case)
        assert planned.escalation_required is True
        
        logs = get_logs(audit_db_path)
        halt_logs = [l for l in logs if l["case_id"] == "C-HALT"]
        
        # Because _audit_planning is skipped for circuit breaker halts, there are no audit logs created for C-HALT
        # This correctly prevents downstream action events from being falsely linked
        assert len(halt_logs) == 0
    finally:
        app.config.settings.circuit_breaker_threshold = old_threshold
        app.config.settings.circuit_breaker_window_minutes = old_window

def test_failed_recovery_stops_causal_chain(orchestrator, audit_db_path):
    # Test E
    case = create_case("C-FAIL")
    # For a high value case, routing will be human review, execution is skipped
    case.amount = 100000 
    
    planned = orchestrator.process_case(case)
    assert planned.escalation_required is True
    
    result = orchestrator.execute_recovery(case, planned)
    
    logs = get_logs(audit_db_path)
    fail_logs = [l for l in logs if l["case_id"] == "C-FAIL"]
    
    # Should only have diagnosis and routing. Action was skipped.
    assert len(fail_logs) == 2
    assert fail_logs[0]["diagnosis_result"] is not None
    assert fail_logs[1]["routing_decision"] is not None
    assert fail_logs[1]["causation_id"] == fail_logs[0]["id"]
    
    # No third event because execution was skipped
    
    # Test F (No circular)
    assert fail_logs[1]["causation_id"] != fail_logs[1]["id"]

from app.services.conversation_orchestrator import ConversationOrchestrator
from app.models.payment_status import PaymentStatusResult, PaymentStatus
from app.models.voice_context import RecoveryContext
from app.orchestration.recovery_lifecycle import RecoveryLifecycleState

def test_settlement_audit_event_created_on_success(audit_logger, audit_db_path):
    orchestrator = ConversationOrchestrator(
        intent_classifier=None,
        llm=None,
        action_executor=None,
        audit_logger=audit_logger,
    )
    
    context = RecoveryContext(
        case_id="C-SETTLE-001",
        customer_name="John",
        customer_phone="1234567890",
        amount=1500,
        currency="INR",
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        retry_count=0,
        recovery_lifecycle_state=RecoveryLifecycleState.PAYMENT_VERIFICATION,
        payment_link_id="plink_123",
        audit_id=1234 # Mock preceding event
    )
    
    # Fake verification
    result = PaymentStatusResult(
        status=PaymentStatus.PAID,
        payment_link_id="plink_123",
        amount=1500.0,
        message="Paid"
    )
    
    # Process
    orchestrator._apply_payment_verification_lifecycle(
        context=context,
        payment_result=result,
    )
    
    # Verify DB
    logs = get_logs(audit_db_path)
    settlement_logs = [l for l in logs if l["action_taken"] == "verified_settlement"]
    
    assert len(settlement_logs) == 1
    settlement_event = settlement_logs[0]
    
    # 2. Correct payment reference
    assert settlement_event["action_outcome"] == "plink_123"
    
    # 3. Correct causation
    assert settlement_event["causation_id"] == 1234
    
    # Context should be updated to point to the settlement event
    assert context.audit_id == settlement_event["id"]
    
    # 4. Hash integrity
    verifier = AuditVerifier(audit_logger.storage)
    assert verifier.verify().is_valid is True
    
    # 5. Duplicate PAID protection
    # Run process again on the same context (which is now RECOVERED)
    orchestrator._apply_payment_verification_lifecycle(
        context=context,
        payment_result=result,
    )
    
    logs_after = get_logs(audit_db_path)
    settlement_logs_after = [l for l in logs_after if l["action_taken"] == "verified_settlement"]
    
    # Number of verified_settlement events remains exactly one
    assert len(settlement_logs_after) == 1

def test_failed_payment_does_not_create_settlement(audit_logger, audit_db_path):
    orchestrator = ConversationOrchestrator(
        intent_classifier=None,
        llm=None,
        action_executor=None,
        audit_logger=audit_logger,
    )
    
    context = RecoveryContext(
        case_id="C-SETTLE-002",
        customer_name="John",
        customer_phone="1234567890",
        amount=1500,
        currency="INR",
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        retry_count=0,
        recovery_lifecycle_state=RecoveryLifecycleState.PAYMENT_VERIFICATION,
        payment_link_id="plink_123",
        audit_id=1235
    )
    
    # Fake verification
    result = PaymentStatusResult(
        status=PaymentStatus.FAILED,
        payment_link_id="plink_123",
        amount=1500.0,
        message="Failed"
    )
    
    orchestrator._apply_payment_verification_lifecycle(
        context=context,
        payment_result=result,
    )
    
    # 6. Failed payment
    logs = get_logs(audit_db_path)
    settlement_logs = [l for l in logs if l["action_taken"] == "verified_settlement"]
    assert len(settlement_logs) == 0

def test_unknown_payment_does_not_create_settlement(audit_logger, audit_db_path):
    orchestrator = ConversationOrchestrator(
        intent_classifier=None,
        llm=None,
        action_executor=None,
        audit_logger=audit_logger,
    )
    
    context = RecoveryContext(
        case_id="C-SETTLE-003",
        customer_name="John",
        customer_phone="1234567890",
        amount=1500,
        currency="INR",
        failure_type="soft_decline",
        urgency_score=50,
        value_score=50,
        retry_count=0,
        recovery_lifecycle_state=RecoveryLifecycleState.PAYMENT_VERIFICATION,
        payment_link_id="plink_123",
        audit_id=1236
    )
    
    # Fake verification
    result = PaymentStatusResult(
        status=PaymentStatus.NOT_FOUND,
        payment_link_id="plink_123",
        amount=1500.0,
        message="Unknown"
    )
    
    orchestrator._apply_payment_verification_lifecycle(
        context=context,
        payment_result=result,
    )
    
    # 7. Unknown payment status
    logs = get_logs(audit_db_path)
    settlement_logs = [l for l in logs if l["action_taken"] == "verified_settlement"]
    assert len(settlement_logs) == 0

def test_causal_chain_retrieval_success(audit_logger):
    # Construct: Diagnosis -> Routing -> Intervention -> Conversation -> Verified Settlement + unrelated sibling
    case_id = "C-RETRIEVE-001"
    
    id1 = audit_logger.log_diagnosis(case_id, "soft_decline", "Failed", causation_id=None)
    id2 = audit_logger.log_routing(case_id, "human", "rule1", causation_id=id1)
    
    # Unrelated sibling (e.g. failed retry of routing)
    id_sibling = audit_logger.log_routing(case_id, "retry", "rule2", causation_id=id1)
    
    id3 = audit_logger.log_action(case_id, "outreach", "success", causation_id=id2)
    id4 = audit_logger.log_conversation(case_id, "I paid", "payment_confirmation", 0.9, "checking", "checked", "Ok", causation_id=id3)
    id5 = audit_logger.log_action(case_id, "verified_settlement", "plink_123", causation_id=id4)
    
    path = audit_logger.get_causal_path(case_id)
    assert len(path) == 5
    # Order: root to terminal
    assert path[0]["id"] == id1
    assert path[1]["id"] == id2
    assert path[2]["id"] == id3
    assert path[3]["id"] == id4
    assert path[4]["id"] == id5
    
    # Sibling not in path
    assert id_sibling not in [e["id"] for e in path]

def test_causal_chain_cycle_protection(audit_logger, audit_db_path):
    case_id = "C-CYCLE-001"
    
    id1 = audit_logger.log_diagnosis(case_id, "soft_decline", "Failed", causation_id=None)
    id2 = audit_logger.log_routing(case_id, "human", "rule1", causation_id=id1)
    
    # Manually tamper with DB to create a cycle
    conn = sqlite3.connect(audit_db_path)
    conn.execute("UPDATE audit_logs SET causation_id = ? WHERE id = ?", (id2, id1))
    conn.commit()
    conn.close()
    
    with pytest.raises(ValueError, match="cycle detected"):
        audit_logger.get_causal_path(case_id)

def test_causal_chain_broken_link(audit_logger):
    case_id = "C-BROKEN-001"
    
    # causation_id references non-existent parent 9999
    audit_logger.log_routing(case_id, "human", "rule1", causation_id=9999)
    
    with pytest.raises(ValueError, match="not found in case"):
        audit_logger.get_causal_path(case_id)

def test_causal_chain_incomplete_case(audit_logger):
    case_id = "C-INCOMPLETE-001"
    id1 = audit_logger.log_diagnosis(case_id, "soft_decline", "Failed", causation_id=None)
    id2 = audit_logger.log_routing(case_id, "human", "rule1", causation_id=id1)
    
    path = audit_logger.get_causal_path(case_id)
    assert len(path) == 2
    assert path[0]["id"] == id1
    assert path[1]["id"] == id2

from fastapi.testclient import TestClient
import unittest.mock

def test_causal_chain_api_endpoint(audit_logger):
    from app.main import app
    
    with unittest.mock.patch("app.api.routes._get_audit_logger", return_value=audit_logger), \
         unittest.mock.patch("app.api.routes._get_case"):
        client = TestClient(app)
        
        case_id = "C-API-001"
        id1 = audit_logger.log_diagnosis(case_id, "soft_decline", "Failed", causation_id=None)
        id2 = audit_logger.log_routing(case_id, "human", "rule1", causation_id=id1)
        id3 = audit_logger.log_action(case_id, "verified_settlement", "plink_123", causation_id=id2)
        
        response = client.get(f"/api/cases/{case_id}/causal-chain")
        assert response.status_code == 200
        data = response.json()
        assert "causal_chain" in data
        assert data["status"] == "complete"
        assert len(data["causal_chain"]) == 3

