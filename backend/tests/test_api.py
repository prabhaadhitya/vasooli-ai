from datetime import datetime

from fastapi.testclient import TestClient

from app.main import app
from app.api.state import batch_result_store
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
from unittest.mock import patch
from app.models.conversation_state import ConversationState
from app.models.agent_action import AgentAction
from app.models.voice_intent import CustomerIntent
from app.agents.guardrails import GuardrailResult
from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
            


client = TestClient(app)


def create_case(
    case_id="CASE-001",
):

    return Case(
        case_id=case_id,
        source="test",
        amount=1000,
        customer_reference="CUSTOMER-001",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def create_result(case):

    decision = RoutingDecision(
        case_id=case.case_id,
        failure_type=case.failure_type,
        action=RecoveryAction.AUTO_RETRY,
        rule_triggered="test",
        reason="Test result.",
    )

    return RecoveryResult(
        case_id=case.case_id,
        lifecycle_state=(
            RecoveryLifecycleState.PAYMENT_PENDING
        ),
        diagnosis={},
        routing_decision=decision,
        execution_result=None,
        escalation_required=False,
        reason="Test result.",
    )


def seed_batch_result():

    cases = [
        create_case()
    ]

    results = [
        create_result(cases[0])
    ]

    from app.reporting.batch_report import (
        generate_batch_report,
    )

    report = generate_batch_report(
        cases=cases,
        results=results,
    )

    batch_result_store.set_result(
        {
            "total": 1,
            "successful": 1,
            "failed": 0,
            "cases": cases,
            "results": results,
            "report": report,
        }
    )


def setup_function():

    seed_batch_result()


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == (
        "Vasooli AI is running"
    )


def test_health_endpoint():

    response = client.get(
        "/api/health"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"


def test_metrics_endpoint():

    response = client.get(
        "/api/metrics"
    )

    assert response.status_code == 200

    data = response.json()

    assert "total_cases" in data
    assert "total_amount_at_risk" in data
    assert "total_amount_recovered" in data
    assert "recovery_rate" in data


def test_cases_endpoint():

    response = client.get(
        "/api/cases"
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)
    assert len(data) == 1


def test_case_detail_endpoint():

    response = client.get(
        "/api/cases/CASE-001"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["case_id"] == "CASE-001"


def test_missing_case_detail_endpoint():

    response = client.get(
        "/api/cases/CASE-DOES-NOT-EXIST"
    )

    assert response.status_code == 404


def test_case_conversation_endpoint():

    response = client.get(
        "/api/cases/CASE-001/conversation"
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)


def test_case_audit_endpoint():

    response = client.get(
        "/api/cases/CASE-001/audit"
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)


def test_case_timeline_endpoint():

    response = client.get(
        "/api/cases/CASE-001/timeline"
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)

def test_run_endpoint():

    fake_result = {
        "total": 60,
        "successful": 60,
        "failed": 0,
        "cases": [],
        "results": [],
        "report": None,
    }

    with patch(
        "app.api.routes.VasooliPipeline"
    ) as pipeline_class:

        pipeline_class.return_value.run.return_value = (
            fake_result
        )

        response = client.post(
            "/api/run"
        )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 60
    assert data["successful"] == 60
    assert data["failed"] == 0

    pipeline_class.return_value.run.assert_called_once()

def test_metrics_endpoint_without_result():
    batch_result_store._result = None

    response = client.get(
        "/api/metrics"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_cases"] == 0
    assert data["total_amount_at_risk"] == 0
    assert data["total_amount_recovered"] == 0
    assert data["recovery_rate"] == 0


def test_cases_endpoint_without_result():
    batch_result_store._result = None

    response = client.get(
        "/api/cases"
    )

    assert response.status_code == 200

    assert response.json() == []


def test_create_case_success():
    payload = {
        "customer_reference": "NEW-CUST-1",
        "amount": 5000,
        "failure_type": "soft_decline",
        "customer_phone": "+919876543210"
    }

    fake_case = create_case("CASE-TEST")
    fake_result = create_result(fake_case)

    with patch("app.api.routes.VasooliPipeline") as pipeline_class:
        pipeline_inst = pipeline_class.return_value
        pipeline_inst.recovery_orchestrator.process_case.return_value = fake_result
        pipeline_inst.recovery_orchestrator.execute_recovery.return_value = fake_result
        
        response = client.post("/api/cases", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert "case" in data
    assert "result" in data
    assert data["case"]["customer_reference"] == "NEW-CUST-1"
    assert data["case"]["amount"] == 5000.0
    assert data["case"]["failure_type"] == "soft_decline"
    assert data["case"]["customer_phone"] == "+919876543210"

    # Check store updated
    from app.api.state import batch_result_store
    store = batch_result_store.get_result()
    assert store is not None
    assert any(c.customer_reference == "NEW-CUST-1" for c in store["cases"])


def test_create_case_invalid_amount():
    payload = {
        "customer_reference": "NEW-CUST-1",
        "amount": -5000,
        "failure_type": "soft_decline"
    }
    response = client.post("/api/cases", json=payload)
    assert response.status_code == 422


def test_create_case_invalid_failure_type():
    payload = {
        "customer_reference": "NEW-CUST-1",
        "amount": 5000,
        "failure_type": "invalid_type"
    }
    response = client.post("/api/cases", json=payload)
    assert response.status_code == 400


def test_create_case_pipeline_failure():
    payload = {
        "customer_reference": "NEW-CUST-1",
        "amount": 5000,
        "failure_type": "soft_decline"
    }
    
    with patch("app.api.routes.VasooliPipeline") as pipeline_class:
        pipeline_inst = pipeline_class.return_value
        pipeline_inst.recovery_orchestrator.process_case.side_effect = Exception("Test failure")
        
        response = client.post("/api/cases", json=payload)

    assert response.status_code == 500
    assert "Pipeline failure: Test failure" in response.json()["detail"]


def test_conversation_context_persistence():
    case_id = "CASE-001"
    
    with patch("app.api.routes.create_voice_pipeline") as mock_pipeline:
        mock_orchestrator = mock_pipeline.return_value.orchestrator
        
        def mock_process_message_turn_1(session, context, *args, **kwargs):
            context.payment_link_id = "plink_test_123"
            from app.models.conversation_state import ConversationState
            from app.models.agent_action import AgentAction
            from app.models.voice_intent import CustomerIntent
            from app.agents.guardrails import GuardrailResult
            from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
            return {
                "response_text": "Here is link",
                "intent": CustomerIntent.UNKNOWN,
                "action": AgentAction.NONE,
                "state": ConversationState.START,
                "recovery_lifecycle_state": RecoveryLifecycleState.IN_CONVERSATION,
                "turn_count": 1,
                "customer_guardrail": GuardrailResult(allowed=True, requires_human_review=False, reason=""),
                "execution_result": None,
            }
            
        mock_orchestrator.process_message.side_effect = mock_process_message_turn_1
        
        payload1 = {"message": "I want to pay"}
        res1 = client.post(f"/api/cases/{case_id}/conversation", json=payload1)
        assert res1.status_code == 200
        
        context_captured = []
        def mock_process_message_turn_2(session, context, *args, **kwargs):
            context_captured.append(context.payment_link_id)
            from app.models.conversation_state import ConversationState
            from app.models.agent_action import AgentAction
            from app.models.voice_intent import CustomerIntent
            from app.agents.guardrails import GuardrailResult
            from app.orchestration.recovery_lifecycle import RecoveryLifecycleState
            return {
                "response_text": "Checking",
                "intent": CustomerIntent.UNKNOWN,
                "action": AgentAction.NONE,
                "state": ConversationState.START,
                "recovery_lifecycle_state": RecoveryLifecycleState.IN_CONVERSATION,
                "turn_count": 2,
                "customer_guardrail": GuardrailResult(allowed=True, requires_human_review=False, reason=""),
                "execution_result": None,
            }
            
        mock_orchestrator.process_message.side_effect = mock_process_message_turn_2
        
        payload2 = {"message": "I paid"}
        res2 = client.post(f"/api/cases/{case_id}/conversation", json=payload2)
        assert res2.status_code == 200
        
        assert len(context_captured) == 1
        assert context_captured[0] == "plink_test_123"