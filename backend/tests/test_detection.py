from pathlib import Path

from app.agents.detection import DetectionAgent
from app.models.case import Case


def test_detection_loads_cases():
    data_path = (
        Path(__file__).parent.parent
        / "app"
        / "data"
        / "seed_data.json"
    )

    agent = DetectionAgent(data_path)
    cases = agent.detect()

    assert len(cases) == 60


def test_detection_returns_case_objects():
    data_path = (
        Path(__file__).parent.parent
        / "app"
        / "data"
        / "seed_data.json"
    )

    agent = DetectionAgent(data_path)
    cases = agent.detect()

    assert all(isinstance(case, Case) for case in cases)


def test_detection_preserves_case_information():
    data_path = (
        Path(__file__).parent.parent
        / "app"
        / "data"
        / "seed_data.json"
    )

    agent = DetectionAgent(data_path)
    cases = agent.detect()

    assert all(case.case_id.startswith("CASE-") for case in cases)
    assert all(case.amount > 0 for case in cases)
    assert all(case.customer_reference for case in cases)