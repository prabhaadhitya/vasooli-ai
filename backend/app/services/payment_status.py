from app.models.payment_status import PaymentStatus


def normalize_payment_link_status(
    razorpay_response: dict,
) -> PaymentStatus:

    status = str(
        razorpay_response.get("status", "")
    ).lower()

    if status in {
        "paid",
        "captured",
    }:
        return PaymentStatus.PAID

    if status in {
        "created",
        "active",
        "partially_paid",
        "pending",
    }:
        return PaymentStatus.PENDING

    if status in {
        "cancelled",
        "expired",
        "failed",
    }:
        return PaymentStatus.FAILED

    return PaymentStatus.NOT_FOUND