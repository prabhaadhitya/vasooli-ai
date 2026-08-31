from app.services.razorpay_client import RazorpayClient


def test_create_or_get_reuses_existing_payment_link():
    class FakePaymentLinkAPI:

        def __init__(self):
            self.create_calls = 0

        def fetch_all(self, params):
            assert params["reference_id"] == "VASOOLI-CASE-123"

            return {
                "payment_links": [
                    {
                        "id": "plink_EXISTING",
                        "short_url": "https://rzp.io/existing",
                        "status": "created",
                    }
                ]
            }

        def create(self, data):
            self.create_calls += 1

            return {
                "id": "plink_NEW",
                "short_url": "https://rzp.io/new",
                "status": "created",
            }

    class FakeClient:
        def __init__(self):
            self.payment_link = FakePaymentLinkAPI()

    client = RazorpayClient.__new__(
        RazorpayClient
    )

    client.client = FakeClient()

    result = client.create_or_get_payment_link(
        amount=5000,
        reference_id="VASOOLI-CASE-123",
        description="Test recovery",
    )

    assert result["id"] == "plink_EXISTING"
    assert result["short_url"] == (
        "https://rzp.io/existing"
    )

    assert (
        client.client.payment_link.create_calls
        == 0
    )

def test_create_or_get_creates_when_no_usable_link_exists():
    class FakePaymentLinkAPI:

        def __init__(self):
            self.create_calls = 0

        def fetch_all(self, params):
            return {
                "payment_links": []
            }

        def create(self, data):
            self.create_calls += 1

            return {
                "id": "plink_NEW",
                "short_url": "https://rzp.io/new",
                "status": "created",
            }

    class FakeClient:
        def __init__(self):
            self.payment_link = FakePaymentLinkAPI()

    client = RazorpayClient.__new__(
        RazorpayClient
    )

    client.client = FakeClient()

    result = client.create_or_get_payment_link(
        amount=5000,
        reference_id="VASOOLI-CASE-456",
        description="Test recovery",
    )

    assert result["id"] == "plink_NEW"

    assert (
        client.client.payment_link.create_calls
        == 1
    )