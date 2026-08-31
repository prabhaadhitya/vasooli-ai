from app.services.communication import CommunicationService


def test_text_nudge_is_simulated():
    service = CommunicationService()

    result = service.send_text_nudge(
        case_id="CASE-TEST",
        payment_url="https://rzp.io/test123",
    )

    assert result.status == "simulated"
    assert result.channel == "text"
    assert result.payment_url == "https://rzp.io/test123"


def test_text_message_contains_payment_link():
    service = CommunicationService()

    result = service.send_text_nudge(
        case_id="CASE-TEST",
        payment_url="https://rzp.io/test123",
    )

    assert "https://rzp.io/test123" in result.message