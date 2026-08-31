from dataclasses import dataclass
from datetime import datetime, timedelta

from app.config import settings
from app.models.case import Case
from app.models.voice_intent import CustomerIntent


@dataclass
class GuardrailResult:
    allowed: bool
    requires_human_review: bool
    reason: str


class GuardrailAgent:

    def check_retry_limit(
        self,
        case: Case,
    ) -> GuardrailResult:

        if (case.retry_history.count >= settings.max_retry_attempts):
            return GuardrailResult(
                allowed=False,
                requires_human_review=False,
                reason=(
                    "Maximum retry attempts reached."
                ),
            )

        return GuardrailResult(
            allowed=True,
            requires_human_review=False,
            reason="Retry limit not reached.",
        )

    def check_amount_threshold(
        self,
        case: Case,
    ) -> GuardrailResult:

        if (case.amount > settings.high_value_threshold):
            return GuardrailResult(
                allowed=False,
                requires_human_review=True,
                reason=(
                    f"Amount ₹{case.amount:.2f} exceeds "
                    f"high-value threshold ₹"
                    f"{settings.high_value_threshold:.2f}."
                ),
            )

        return GuardrailResult(
            allowed=True,
            requires_human_review=False,
            reason=(
                "Amount is within the automated "
                "action limit."
            ),
        )

    def check_cooldown(
        self,
        case: Case,
        last_contact_at: datetime | None = None,
    ) -> GuardrailResult:

        if last_contact_at is None:
            return GuardrailResult(
                allowed=True,
                requires_human_review=False,
                reason="No previous contact found.",
            )

        cooldown = timedelta(
            minutes=settings.outreach_cooldown_minutes
        )

        if (datetime.now() - last_contact_at < cooldown):
            return GuardrailResult(
                allowed=False,
                requires_human_review=False,
                reason=(
                    "Outreach cooldown is still active."
                ),
            )

        return GuardrailResult(
            allowed=True,
            requires_human_review=False,
            reason=(
                "Outreach cooldown has passed."
            ),
        )

    def check_customer_response(
        self,
        disputed: bool = False,
        declined_contact: bool = False,
    ) -> GuardrailResult:

        if disputed:
            return GuardrailResult(
                allowed=False,
                requires_human_review=True,
                reason=(
                    "Customer disputed the charge."
                ),
            )

        if declined_contact:
            return GuardrailResult(
                allowed=False,
                requires_human_review=False,
                reason=(
                    "Customer declined further contact."
                ),
            )

        return GuardrailResult(
            allowed=True,
            requires_human_review=False,
            reason=(
                "No dispute or contact refusal detected."
            ),
        )

    def check_customer_intent(
        self,
        intent: CustomerIntent,
    ) -> GuardrailResult:

        if (intent == CustomerIntent.DISPUTES_PAYMENT):
            return self.check_customer_response(
                disputed=True,
            )

        if (intent == CustomerIntent.DECLINES):
            return self.check_customer_response(
                declined_contact=True,
            )

        return self.check_customer_response()