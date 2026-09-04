from app.config import settings
from app.core.interfaces.sms import SMSProvider
from app.providers.sms.twilio_provider import (
    TwilioSMSProvider,
)


def create_sms_provider() -> SMSProvider:
    provider = settings.sms_provider.lower()

    if provider == "twilio":
        return TwilioSMSProvider()

    raise ValueError(
        f"Unsupported SMS provider: {provider}"
    )