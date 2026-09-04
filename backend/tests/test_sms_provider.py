from app.providers.sms.twilio_provider import (
    TwilioSMSProvider,
)


class FakeMessage:
    sid = "SM_TEST123"


class FakeMessages:

    def __init__(self):
        self.calls = []

    def create(
        self,
        body,
        from_,
        to,
    ):
        self.calls.append(
            {
                "body": body,
                "from": from_,
                "to": to,
            }
        )

        return FakeMessage()


class FakeTwilioClient:

    def __init__(self):
        self.messages = FakeMessages()


def test_twilio_provider_sends_sms():

    client = FakeTwilioClient()

    provider = TwilioSMSProvider(
        client=client
    )

    provider.from_number = "+15550000000"

    result = provider.send_sms(
        to="+919999999999",
        body="Your payment link is ready.",
    )

    assert result == "SM_TEST123"

    assert len(
        client.messages.calls
    ) == 1

    assert (
        client.messages.calls[0]["to"]
        == "+919999999999"
    )

    assert (
        client.messages.calls[0]["body"]
        == "Your payment link is ready."
    )


def test_twilio_provider_requires_recipient():

    client = FakeTwilioClient()

    provider = TwilioSMSProvider(
        client=client
    )

    provider.from_number = "+15550000000"

    try:
        provider.send_sms(
            to="",
            body="Test message",
        )
        assert False
    except ValueError as exc:
        assert (
            str(exc)
            == "Recipient phone number is required."
        )


def test_twilio_provider_requires_message_body():

    client = FakeTwilioClient()

    provider = TwilioSMSProvider(
        client=client
    )

    provider.from_number = "+15550000000"

    try:
        provider.send_sms(
            to="+919999999999",
            body="",
        )
        assert False
    except ValueError as exc:
        assert (
            str(exc)
            == "SMS body is required."
        )


def test_twilio_provider_requires_from_number():

    client = FakeTwilioClient()

    provider = TwilioSMSProvider(
        client=client
    )

    provider.from_number = ""

    try:
        provider.send_sms(
            to="+919999999999",
            body="Test message",
        )
        assert False
    except ValueError as exc:
        assert (
            str(exc)
            == "Twilio phone number is not configured."
        )