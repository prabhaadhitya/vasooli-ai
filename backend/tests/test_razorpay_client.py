import pytest

from app.services.razorpay_client import RazorpayClient


def test_razorpay_client_requires_key_id(monkeypatch):
    monkeypatch.setattr(
        "app.services.razorpay_client.settings.razorpay_key_id",
        "",
    )

    monkeypatch.setattr(
        "app.services.razorpay_client.settings.razorpay_key_secret",
        "test-secret",
    )

    with pytest.raises(ValueError):
        RazorpayClient()


def test_razorpay_client_requires_secret(monkeypatch):
    monkeypatch.setattr(
        "app.services.razorpay_client.settings.razorpay_key_id",
        "test-key",
    )

    monkeypatch.setattr(
        "app.services.razorpay_client.settings.razorpay_key_secret",
        "",
    )

    with pytest.raises(ValueError):
        RazorpayClient()


def test_fetch_payment_link_requires_id():
    client = object.__new__(RazorpayClient)

    with pytest.raises(ValueError):
        client.fetch_payment_link("")


def test_fetch_payment_link_calls_razorpay():

    class FakePaymentLinkAPI:

        def fetch(self, payment_link_id):
            assert payment_link_id == "plink_TEST123"

            return {
                "id": "plink_TEST123",
                "status": "paid",
            }

    class FakeClient:
        payment_link = FakePaymentLinkAPI()

    client = object.__new__(RazorpayClient)
    client.client = FakeClient()

    result = client.fetch_payment_link(
        "plink_TEST123"
    )

    assert result["id"] == "plink_TEST123"
    assert result["status"] == "paid"