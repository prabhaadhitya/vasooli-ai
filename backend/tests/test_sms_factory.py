from app.config import settings
from app.providers.sms_factory import (
    create_sms_provider,
)
from app.providers.sms.twilio_provider import (
    TwilioSMSProvider,
)


def test_sms_factory_creates_twilio_provider():

    original_provider = settings.sms_provider

    try:
        settings.sms_provider = "twilio"

        provider = create_sms_provider()

        assert isinstance(
            provider,
            TwilioSMSProvider,
        )

    finally:
        settings.sms_provider = (
            original_provider
        )


def test_sms_factory_rejects_unknown_provider():

    original_provider = settings.sms_provider

    try:
        settings.sms_provider = "unknown"

        try:
            create_sms_provider()
            assert False
        except ValueError as exc:
            assert (
                "Unsupported SMS provider"
                in str(exc)
            )

    finally:
        settings.sms_provider = (
            original_provider
        )