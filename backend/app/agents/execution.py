from dataclasses import dataclass
from datetime import datetime

from app.models.case import Case
from app.models.routing import (
    RecoveryAction,
    RoutingDecision,
)
from app.services.razorpay_client import (
    RazorpayClient,
)


@dataclass
class ExecutionResult:
    case_id: str
    action: str
    status: str
    message: str
    reference: str | None = None
    payment_url: str | None = None


class ExecutionAgent:

    def __init__(
        self,
        razorpay_client: RazorpayClient,
        guardrails=None,
    ):
        self.razorpay_client = razorpay_client
        self.guardrails = guardrails

        # Temporary in-process outreach tracking.
        #
        # Persistent contact history will be introduced
        # later as part of the persistence/reporting work.
        self._last_outreach_at: dict[
            str,
            datetime,
        ] = {}

    def execute(
        self,
        case: Case,
        decision: RoutingDecision,
        customer_consented: bool = False,
    ) -> ExecutionResult:

        # --------------------------------------------------
        # 1. Automatic retry
        # --------------------------------------------------

        if decision.action == RecoveryAction.AUTO_RETRY:

            return self._simulate_retry(case)

        # --------------------------------------------------
        # 2. Outreach / customer-contact actions
        # --------------------------------------------------

        if decision.action in (
            RecoveryAction.TEXT_NUDGE,
            RecoveryAction.VOICE_CALL,
        ):

            # Customer consent is required before creating
            # a payment-recovery action.
            if not customer_consented:

                return ExecutionResult(
                    case_id=case.case_id,
                    action=decision.action.value,
                    status="consent_required",
                    message=(
                        "Customer consent is required "
                        "before payment recovery."
                    ),
                )

            # --------------------------------------------------
            # 2A. Outreach cooldown
            # --------------------------------------------------

            if self.guardrails is not None:

                last_contact_at = (
                    self._last_outreach_at.get(
                        case.case_id
                    )
                )

                cooldown_check = (
                    self.guardrails.check_cooldown(
                        case=case,
                        last_contact_at=last_contact_at,
                    )
                )

                if not cooldown_check.allowed:

                    return ExecutionResult(
                        case_id=case.case_id,
                        action=decision.action.value,
                        status="blocked",
                        message=cooldown_check.reason,
                    )

            # --------------------------------------------------
            # 2B. Create payment link
            # --------------------------------------------------

            try:

                result = (
                    self._create_payment_link(
                        case,
                        decision,
                    )
                )

            except Exception:

                return ExecutionResult(
                    case_id=case.case_id,
                    action=decision.action.value,
                    status="failed",
                    message=(
                        "Payment action could not be "
                        "completed because the payment "
                        "provider is temporarily "
                        "unavailable."
                    ),
                )

            # Record successful outreach only after the
            # external action succeeds.
            if result.status == "executed":

                self._last_outreach_at[
                    case.case_id
                ] = datetime.now()

            return result

        # --------------------------------------------------
        # 3. Unsupported action
        # --------------------------------------------------

        return ExecutionResult(
            case_id=case.case_id,
            action=decision.action.value,
            status="blocked",
            message="Unsupported recovery action.",
        )

    # --------------------------------------------------
    # Automatic retry
    # --------------------------------------------------

    def _simulate_retry(
        self,
        case: Case,
    ) -> ExecutionResult:

        return ExecutionResult(
            case_id=case.case_id,
            action=RecoveryAction.AUTO_RETRY.value,
            status="simulated",
            message=(
                "Test-mode automatic retry simulated."
            ),
            reference=f"RETRY-{case.case_id}",
        )

    # --------------------------------------------------
    # Payment-link creation
    # --------------------------------------------------

    def _create_payment_link(
        self,
        case: Case,
        decision: RoutingDecision,
    ) -> ExecutionResult:

        reference_id = (
            f"VASOOLI-{case.case_id}"
        )

        payment_link = (
            self.razorpay_client.create_or_get_payment_link(
                amount=case.amount,
                reference_id=reference_id,
                description=(
                    f"Vasooli AI recovery for "
                    f"{case.case_id}"
                ),
            )
        )

        return ExecutionResult(
            case_id=case.case_id,
            action=decision.action.value,
            status="executed",
            message=(
                "Razorpay payment link is ready."
            ),
            reference=payment_link["id"],
            payment_url=payment_link["short_url"],
        )