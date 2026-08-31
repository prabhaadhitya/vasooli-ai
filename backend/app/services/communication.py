from dataclasses import dataclass


@dataclass
class CommunicationResult:
    case_id: str
    channel: str
    status: str
    message: str
    payment_url: str | None = None


class CommunicationService:
    def send_text_nudge(
        self,
        case_id: str,
        payment_url: str,
    ) -> CommunicationResult:

        message = (
            "Hi! Your recent payment could not be completed. "
            "You can complete it securely using this payment link: "
            f"{payment_url}"
        )

        return CommunicationResult(
            case_id=case_id,
            channel="text",
            status="simulated",
            message=message,
            payment_url=payment_url,
        )