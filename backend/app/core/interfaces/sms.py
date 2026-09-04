from abc import ABC, abstractmethod


class SMSProvider(ABC):

    @abstractmethod
    def send_sms(
        self,
        to: str,
        body: str,
    ) -> str:
        """
        Send an SMS message.

        Returns:
            Provider message identifier.
        """
        pass