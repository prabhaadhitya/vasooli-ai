import json
from pathlib import Path

from app.models.case import Case


class DetectionAgent:
    def __init__(self, data_path: str | Path):
        self.data_path = Path(data_path)

    def detect(self) -> list[Case]:
        if not self.data_path.exists():
            raise FileNotFoundError(
                f"Dataset not found: {self.data_path}"
            )

        with open(self.data_path, "r", encoding="utf-8") as file:
            raw_records = json.load(file)

        cases = []

        for record in raw_records:
            case = Case.model_validate(record)
            cases.append(case)

        return cases