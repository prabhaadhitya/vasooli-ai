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