from pathlib import Path

from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage
from app.agents.detection import DetectionAgent
from app.pipeline import VasooliPipeline


class FakeDiagnosisAgent:

    def diagnose(self, case):

        from app.models.diagnosis import DiagnosisResult

        return DiagnosisResult(
            case_id=case.case_id,
            failure_type=case.failure_type,
            confidence=1.0,
            reasoning="Test diagnosis.",
            urgency_score=50,
            value_score=50,
        )


def test_pipeline_returns_batch_results(tmp_path):

    pipeline = VasooliPipeline.__new__(
        VasooliPipeline
    )

    data_path = (
        Path(__file__).parent.parent
        / "app"
        / "data"
        / "seed_data.json"
    )

    pipeline.detection_agent = DetectionAgent(
        data_path
    )

    pipeline.diagnosis_agent = (
        FakeDiagnosisAgent()
    )

    database_path = tmp_path / "test_audit.db"

    pipeline.audit_storage = AuditStorage(
        database_path
    )

    pipeline.audit_logger = AuditLogger(
        pipeline.audit_storage
    )

    result = pipeline.run()

    assert "total" in result
    assert "successful" in result
    assert "failed" in result

    assert "cases" in result
    assert "results" in result
    assert "report" in result

    assert isinstance(result["cases"], list)
    assert isinstance(result["results"], list)

    assert result["total"] == len(result["cases"])
    assert len(result["results"]) == result["successful"]