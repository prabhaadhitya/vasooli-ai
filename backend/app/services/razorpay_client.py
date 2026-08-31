import razorpay

from app.config import settings


class RazorpayClient:

    def __init__(self):

        if not settings.razorpay_key_id:
            raise ValueError(
                "RAZORPAY_KEY_ID is not configured."
            )

        if not settings.razorpay_key_secret:
            raise ValueError(
                "RAZORPAY_KEY_SECRET is not configured."
            )

        self.client = razorpay.Client(
            auth=(
                settings.razorpay_key_id,
                settings.razorpay_key_secret,
            )
        )

    def create_payment_link(
        self,
        amount: float,
        reference_id: str,
        description: str,
    ) -> dict:

        amount_in_paise = int(
            round(amount * 100)
        )

        data = {
            "amount": amount_in_paise,
            "currency": "INR",
            "accept_partial": False,
            "reference_id": reference_id,
            "description": description,
            "reminder_enable": True,
        }

        return self.client.payment_link.create(
            data
        )

    def create_or_get_payment_link(
        self,
        amount: float,
        reference_id: str,
        description: str,
    ) -> dict:
        """
        Return an existing usable payment link for the
        reference_id, otherwise create a new one.

        This makes payment-link creation idempotent for
        a recovery case.
        """

        existing = (
            self.client.payment_link.fetch_all(
                {
                    "reference_id": reference_id
                }
            )
        )

        payment_links = existing.get(
            "payment_links",
            []
        )

        # Reuse an existing usable payment link.
        for payment_link in payment_links:

            status = payment_link.get(
                "status"
            )

            if status in (
                "created",
                "partially_paid",
            ):
                return payment_link

        # No usable existing link was found.
        return self.create_payment_link(
            amount=amount,
            reference_id=reference_id,
            description=description,
        )

    def fetch_payment_link(
        self,
        payment_link_id: str,
    ) -> dict:

        if not payment_link_id:
            raise ValueError(
                "payment_link_id is required."
            )

        return self.client.payment_link.fetch(
            payment_link_id
        )