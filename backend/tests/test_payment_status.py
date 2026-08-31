from app.models.payment_status import PaymentStatus
from app.services.payment_status import (
    normalize_payment_link_status,
)


def test_paid_status():

    result = normalize_payment_link_status(
        {"status": "paid"}
    )

    assert result == PaymentStatus.PAID


def test_captured_status():

    result = normalize_payment_link_status(
        {"status": "captured"}
    )

    assert result == PaymentStatus.PAID


def test_created_status_is_pending():

    result = normalize_payment_link_status(
        {"status": "created"}
    )

    assert result == PaymentStatus.PENDING


def test_active_status_is_pending():

    result = normalize_payment_link_status(
        {"status": "active"}
    )

    assert result == PaymentStatus.PENDING


def test_cancelled_status_is_failed():

    result = normalize_payment_link_status(
        {"status": "cancelled"}
    )

    assert result == PaymentStatus.FAILED


def test_expired_status_is_failed():

    result = normalize_payment_link_status(
        {"status": "expired"}
    )

    assert result == PaymentStatus.FAILED


def test_unknown_status_is_not_found():

    result = normalize_payment_link_status(
        {"status": "something_unknown"}
    )

    assert result == PaymentStatus.NOT_FOUND


def test_missing_status_is_not_found():

    result = normalize_payment_link_status({})

    assert result == PaymentStatus.NOT_FOUND