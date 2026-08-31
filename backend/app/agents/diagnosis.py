from app.models.case import Case, FailureType
from app.models.diagnosis import DiagnosisResult
from app.core.interfaces.diagnosis_llm import DiagnosisLLM


DIAGNOSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "failure_type": {
            "type": "string",
            "enum": [failure_type.value for failure_type in FailureType],
        },
        "urgency_score": {
            "type": "number",
            "minimum": 0,
            "maximum": 100,
        },
        "value_score": {
            "type": "number",
            "minimum": 0,
            "maximum": 100,
        },
        "reasoning": {
            "type": "string",
        },
    },
    "required": [
        "failure_type",
        "urgency_score",
        "value_score",
        "reasoning",
    ],
    "additionalProperties": False,
}


class DiagnosisAgent:
    def __init__(self, llm_client: DiagnosisLLM):
        self.llm_client = llm_client

    def diagnose(self, case: Case) -> DiagnosisResult:
        prompt = self._build_prompt(case)

        result = self.llm_client.generate_json(
            prompt,
            DIAGNOSIS_SCHEMA,
        )

        diagnosis = DiagnosisResult(
            case_id=case.case_id,
            failure_type=result["failure_type"],
            urgency_score=result["urgency_score"],
            value_score=result["value_score"],
            reasoning=result["reasoning"],
        )

        return diagnosis

    def _build_prompt(self, case: Case) -> str:
        return f"""
          You are the diagnosis agent for Vasooli AI.

          Analyze this revenue-at-risk case and classify its root cause.

          Case:
          - Case ID: {case.case_id}
          - Amount: ₹{case.amount}
          - Customer: {case.customer_reference}
          - Current failure type signal: {case.failure_type.value if case.failure_type else "unknown"}
          - Timestamp: {case.timestamp.isoformat()}
          - Previous retry count: {case.retry_history.count}
          - Previous actions: {case.retry_history.previous_actions}

          Allowed failure types:
          - soft_decline
          - hard_decline
          - checkout_abandonment
          - mandate_failure
          - overdue_receivable

          Rules:
          1. Choose exactly one allowed failure type.
          2. Give urgency_score from 0 to 100.
          3. Give value_score from 0 to 100.
          4. Explain the signals that led to your classification.
          5. Do not invent information that is not present in the case.
        """