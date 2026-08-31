from datetime import datetime

from app.agents.diagnosis import DiagnosisAgent
from app.models.case import Case, FailureType, RetryRecord
from app.models.diagnosis import DiagnosisResult


class FakeLLMClient:
    def generate_json(self, prompt, schema):
        return {
            "failure_type": "soft_decline",
            "urgency_score": 60,
            "value_score": 70,
            "reasoning": "The payment appears to have failed temporarily.",
        }


def test_diagnosis_returns_result():
    case = Case(
        case_id="CASE-0001",
        source="synthetic",
        amount=5000,
        customer_reference="CUSTOMER-0001",
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
        retry_history=RetryRecord(count=0),
    )

    agent = DiagnosisAgent(FakeLLMClient())

    result = agent.diagnose(case)

    assert isinstance(result, DiagnosisResult)
    assert result.case_id == "CASE-0001"
    assert result.failure_type == FailureType.SOFT_DECLINE


def test_diagnosis_scores_are_valid():
    case = Case(
        case_id="CASE-0002",
        source="synthetic",
        amount=10000,
        customer_reference="CUSTOMER-0002",
        failure_type=FailureType.HARD_DECLINE,
        timestamp=datetime.now(),
    )

    agent = DiagnosisAgent(FakeLLMClient())

    result = agent.diagnose(case)

    assert 0 <= result.urgency_score <= 100
    assert 0 <= result.value_score <= 100


def test_diagnosis_reasoning_exists():
    case = Case(
        case_id="CASE-0003",
        source="synthetic",
        amount=2500,
        customer_reference="CUSTOMER-0003",
        failure_type=FailureType.CHECKOUT_ABANDONMENT,
        timestamp=datetime.now(),
    )

    agent = DiagnosisAgent(FakeLLMClient())

    result = agent.diagnose(case)

    assert result.reasoning