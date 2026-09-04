from twilio.rest import Client

from app.config import settings
from app.core.interfaces.sms import SMSProvider


class TwilioSMSProvider(SMSProvider):

    def __init__(
        self,
        client=None,
    ):
        self.client = client or Client(
            settings.twilio_account_sid,
            settings.twilio_auth_token,
        )

        self.from_number = (
            settings.twilio_phone_number
        )

    def send_sms(
        self,
        to: str,
        body: str,
    ) -> str:

        if not to:
            raise ValueError(
                "Recipient phone number is required."
            )

        if not body:
            raise ValueError(
                "SMS body is required."
            )

        if not self.from_number:
            raise ValueError(
                "Twilio phone number is not configured."
            )

        message = self.client.messages.create(
            body=body,
            from_=self.from_number,
            to=to,
        )

        return message.sid