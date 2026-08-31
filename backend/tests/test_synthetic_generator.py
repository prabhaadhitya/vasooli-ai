# from collections import Counter

from app.data.synthetic_generator import generate_dataset
from app.models.case import FailureType


def test_dataset_has_at_least_50_cases():
    cases = generate_dataset(60)

    assert len(cases) >= 50


def test_dataset_contains_all_failure_types():
    cases = generate_dataset(60)

    failure_types = {
        case.failure_type
        for case in cases
    }

    assert failure_types == set(FailureType)


def test_dataset_has_different_amounts():
    cases = generate_dataset(60)

    amounts = {case.amount for case in cases}

    assert len(amounts) > 1


def test_dataset_has_retry_history():
    cases = generate_dataset(60)

    retry_counts = [
        case.retry_history.count
        for case in cases
    ]

    assert max(retry_counts) >= 2