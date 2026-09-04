from app.agents.execution import (
    ExecutionAgent,
    ExecutionResult,
)
from app.agents.guardrails import GuardrailAgent
from app.models.agent_action import AgentAction
from app.models.case import Case
from app.models.payment_status import (
    PaymentStatus,
    PaymentStatusResult,
)
from app.models.voice_context import RecoveryContext
from app.providers.sms_factory import (
    create_sms_provider,
)
from app.services.payment_status import (
    normalize_payment_link_status,
)
from app.services.voice_action_adapter import (
    map_voice_action_to_recovery_action,
)


class VoiceActionExecutor:

    def __init__(
        self,
        execution_agent: ExecutionAgent,
        guardrail_agent: GuardrailAgent,
        razorpay_client=None,
        sms_provider=None,
    ):
        self.execution_agent = execution_agent
        self.guardrail_agent = guardrail_agent
        self.razorpay_client = razorpay_client

        # SMS provider is dependency-injected for testing.
        #
        # In production, the configured provider is created
        # through the provider factory.
        self.sms_provider = (
            sms_provider
            if sms_provider is not None
            else create_sms_provider()
        )

    def execute(
        self,
        action: AgentAction,
        case: Case,
        customer_consented: bool = False,
        context: RecoveryContext | None = None,
    ):

        # --------------------------------------------------
        # 1. Payment-status verification
        # --------------------------------------------------
        #
        # This is a read-only operation.
        #
        # The customer claim is NEVER treated as proof
        # of payment. Razorpay must verify the payment.

        if action == AgentAction.CHECK_PAYMENT_STATUS:

            return self._check_payment_status(
                context
            )

        # --------------------------------------------------
        # 2. Convert voice action to recovery action
        # --------------------------------------------------

        recovery_action = (
            map_voice_action_to_recovery_action(
                action
            )
        )

        # Conversation-only actions do not trigger
        # external recovery execution.

        if recovery_action is None:
            return None

        # --------------------------------------------------
        # 3. Amount guardrail
        # --------------------------------------------------

        amount_guardrail = (
            self.guardrail_agent.check_amount_threshold(
                case
            )
        )

        if not amount_guardrail.allowed:

            status = (
                "human_review_required"
                if amount_guardrail.requires_human_review
                else "blocked"
            )

            return ExecutionResult(
                case_id=case.case_id,
                action=action.value,
                status=status,
                message=amount_guardrail.reason,
            )

        # --------------------------------------------------
        # 4. Build recovery decision
        # --------------------------------------------------

        from app.models.routing import RoutingDecision

        decision = RoutingDecision(
            case_id=case.case_id,
            failure_type=case.failure_type,
            action=recovery_action,
            rule_triggered="voice_agent",
            reason=(
                f"Voice agent requested: "
                f"{action.value}"
            ),
        )

        # --------------------------------------------------
        # 5. Execute recovery action
        # --------------------------------------------------

        try:

            result = self.execution_agent.execute(
                case=case,
                decision=decision,
                customer_consented=(
                    customer_consented
                ),
            )

        except Exception:
            # External payment providers must never
            # crash the conversation.

            return ExecutionResult(
                case_id=case.case_id,
                action=action.value,
                status="failed",
                message=(
                    "Payment action could not be completed "
                    "because the payment provider is "
                    "temporarily unavailable."
                ),
            )

        # --------------------------------------------------
        # 6. Store payment-link information
        # --------------------------------------------------
        #
        # A successfully created payment link means the
        # recovery case is now waiting for payment.

        if (
            context is not None
            and result.status == "executed"
            and result.payment_url is not None
            and result.reference is not None
        ):

            context.payment_link = (
                result.payment_url
            )

            context.payment_link_id = (
                result.reference
            )

            # Do NOT mark the payment as recovered.
            #
            # A payment link being created only means
            # that payment is pending.

            context.recovery_lifecycle_state = (
                context.recovery_lifecycle_state
            )

            # --------------------------------------------------
            # 7. Send payment link through SMS
            # --------------------------------------------------
            #
            # SMS is part of the payment-link delivery flow.
            #
            # We only attempt SMS when a customer phone number
            # is available.
            #
            # A missing phone number does NOT invalidate the
            # Razorpay payment link that was already created.

            if context.customer_phone:

                sms_body = self._build_payment_link_sms(
                    context=context,
                )

                try:

                    self.sms_provider.send_sms(
                        to=context.customer_phone,
                        body=sms_body,
                    )

                except Exception:
                    # Razorpay succeeded, so do not convert
                    # the complete recovery action into a
                    # payment failure merely because SMS failed.

                    return ExecutionResult(
                        case_id=result.case_id,
                        action=result.action,
                        status="executed",
                        message=(
                            "Razorpay payment link is ready, "
                            "but the payment link could not "
                            "be delivered by SMS."
                        ),
                        reference=result.reference,
                        payment_url=result.payment_url,
                    )

                return ExecutionResult(
                    case_id=result.case_id,
                    action=result.action,
                    status="executed",
                    message=(
                        "Razorpay payment link is ready "
                        "and has been sent by SMS."
                    ),
                    reference=result.reference,
                    payment_url=result.payment_url,
                )

        return result

    # --------------------------------------------------
    # Payment-link SMS
    # --------------------------------------------------

    def _build_payment_link_sms(
        self,
        context: RecoveryContext,
    ) -> str:

        return (
            f"Hi {context.customer_name}, "
            f"your payment link for "
            f"{context.currency} "
            f"{context.amount:,.2f} is ready. "
            f"Please complete your payment using "
            f"this link: {context.payment_link}"
        )

    # --------------------------------------------------
    # Payment-status verification
    # --------------------------------------------------

    def _check_payment_status(
        self,
        context: RecoveryContext | None,
    ) -> PaymentStatusResult:

        # --------------------------------------------------
        # 1. Validate recovery context
        # --------------------------------------------------

        if context is None:

            return PaymentStatusResult(
                status=PaymentStatus.NOT_FOUND,
                payment_link_id="",
                message=(
                    "Recovery context is required "
                    "to check payment status."
                ),
            )

        # --------------------------------------------------
        # 2. Validate payment-link association
        # --------------------------------------------------

        if not context.payment_link_id:

            return PaymentStatusResult(
                status=PaymentStatus.NOT_FOUND,
                payment_link_id="",
                message=(
                    "No payment link is associated "
                    "with this recovery case."
                ),
            )

        # --------------------------------------------------
        # 3. Validate Razorpay client
        # --------------------------------------------------

        if self.razorpay_client is None:

            return PaymentStatusResult(
                status=PaymentStatus.NOT_FOUND,
                payment_link_id=(
                    context.payment_link_id
                ),
                message=(
                    "Payment-status provider is not "
                    "configured."
                ),
            )

        # --------------------------------------------------
        # 4. Query Razorpay
        # --------------------------------------------------

        try:

            response = (
                self.razorpay_client.fetch_payment_link(
                    context.payment_link_id
                )
            )

        except Exception:

            # Never claim payment success when the
            # external provider cannot be reached.

            return PaymentStatusResult(
                status=PaymentStatus.NOT_FOUND,
                payment_link_id=(
                    context.payment_link_id
                ),
                message=(
                    "Payment status could not be verified "
                    "because the payment provider is "
                    "temporarily unavailable."
                ),
            )

        # --------------------------------------------------
        # 5. Normalize provider status
        # --------------------------------------------------

        status = normalize_payment_link_status(
            response
        )

        # --------------------------------------------------
        # 6. Calculate verified amount
        # --------------------------------------------------

        amount = None

        if response.get("amount") is not None:

            amount = (
                response["amount"] / 100
            )

        # --------------------------------------------------
        # 7. Return verified provider result
        # --------------------------------------------------

        return PaymentStatusResult(
            status=status,
            payment_link_id=(
                context.payment_link_id
            ),
            amount=amount,
            message=(
                f"Payment link status verified as "
                f"{status.value}."
            ),
        )