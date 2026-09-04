import json
import random
from datetime import datetime, timedelta
from pathlib import Path

from app.models.case import Case, FailureType, RetryRecord


FAILURE_TYPES = [
    FailureType.SOFT_DECLINE,
    FailureType.HARD_DECLINE,
    FailureType.CHECKOUT_ABANDONMENT,
    FailureType.MANDATE_FAILURE,
    FailureType.OVERDUE_RECEIVABLE,
]


def generate_case(
    case_number: int,
    failure_type: FailureType,
) -> Case:

    amount = round(
        random.uniform(500, 25000),
        2,
    )

    retry_count = random.randint(0, 3)

    previous_actions = []

    if retry_count >= 1:
        previous_actions.append("auto_retry")

    if retry_count >= 2:
        previous_actions.append("text_nudge")

    if retry_count >= 3:
        previous_actions.append("voice_attempt")

    timestamp = datetime.now() - timedelta(
        hours=random.randint(1, 168)
    )

    return Case(
        case_id=f"CASE-{case_number:04d}",
        source="synthetic",
        amount=amount,
        customer_reference=(
            f"CUSTOMER-{case_number:04d}"
        ),
        customer_phone="+916301864103",
        failure_type=failure_type,
        timestamp=timestamp,
        retry_history=RetryRecord(
            count=retry_count,
            previous_actions=previous_actions,
        ),
    )


def generate_dataset(number_of_cases: int = 60) -> list[Case]:
    cases = []

    for case_number in range(1, number_of_cases + 1):
        failure_type = FAILURE_TYPES[(case_number - 1) % len(FAILURE_TYPES)]

        cases.append(
            generate_case(case_number, failure_type)
        )

    random.shuffle(cases)

    return cases


def save_dataset(cases: list[Case]) -> Path:
    output_path = Path(__file__).parent / "seed_data.json"

    data = [
        case.model_dump(mode="json")
        for case in cases
    ]

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2)

    return output_path


if __name__ == "__main__":
    random.seed(42)

    cases = generate_dataset(60)
    output_path = save_dataset(cases)

    print(f"Generated {len(cases)} synthetic cases.")
    print(f"Saved to: {output_path}")