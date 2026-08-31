from app.agents.guardrails import GuardrailAgent
from app.core.interfaces.intent_classifier import IntentClassifier
from app.core.interfaces.voice_llm import VoiceLLM
from app.models.agent_action import AgentAction
from app.models.case import Case
from app.models.conversation import ConversationSession
from app.models.payment_status import (
    PaymentStatus,
    PaymentStatusResult,
)
from app.models.voice_context import RecoveryContext
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
    transition_recovery_state,
)
from app.services.action_policy import determine_action
from app.services.conversation_state import transition_state
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.services.voice_prompt import build_voice_prompt


class ConversationOrchestrator:

    def __init__(
        self,
        intent_classifier: IntentClassifier,
        llm: VoiceLLM,
        action_executor: VoiceActionExecutor | None = None,
        audit_logger=None,
        guardrail_agent: GuardrailAgent | None = None,
    ):
        self.intent_classifier = (
            intent_classifier
        )

        self.llm = llm

        self.action_executor = (
            action_executor
        )

        self.audit_logger = audit_logger

        self.guardrail_agent = (
            guardrail_agent
            if guardrail_agent is not None
            else GuardrailAgent()
        )

    # --------------------------------------------------
    # Conversation audit
    # --------------------------------------------------

    def _audit_conversation(
        self,
        case_id: str,
        customer_message: str,
        intent_result,
        action: AgentAction,
        execution_result,
        response_text: str,
    ) -> None:

        if self.audit_logger is None:
            return

        action_outcome = None

        if execution_result is not None:

            status = getattr(
                execution_result,
                "status",
                None,
            )

            if hasattr(status, "value"):
                status = status.value

            action_outcome = status

        try:

            self.audit_logger.log_conversation(
                case_id=case_id,
                customer_message=(
                    customer_message
                ),
                customer_intent=(
                    intent_result.intent.value
                ),
                intent_confidence=(
                    intent_result.confidence
                ),
                action_taken=(
                    action.value
                ),
                action_outcome=(
                    action_outcome
                ),
                agent_response=(
                    response_text
                ),
            )

        except Exception:
            # Audit must never break the
            # customer conversation.
            pass

    # --------------------------------------------------
    # Recovery lifecycle event
    # --------------------------------------------------

    def _record_recovery_event(
        self,
        case_id: str,
        from_state: RecoveryLifecycleState,
        to_state: RecoveryLifecycleState,
        event: str,
        reason: str,
    ) -> None:

        if self.audit_logger is None:
            return

        try:

            self.audit_logger.log_recovery_event(
                case_id=case_id,
                from_state=from_state,
                to_state=to_state,
                event=event,
                reason=reason,
            )

        except Exception:
            # Lifecycle audit must never break
            # the customer conversation.
            pass

    # --------------------------------------------------
    # Recovery lifecycle transition
    # --------------------------------------------------

    def _transition_recovery_lifecycle(
        self,
        context: RecoveryContext,
        event: str,
        reason: str,
    ) -> RecoveryLifecycleState:

        current_state = (
            context.recovery_lifecycle_state
        )

        try:

            next_state = (
                transition_recovery_state(
                    current_state,
                    event,
                )
            )

        except ValueError:
            # Never silently invent a lifecycle state.
            #
            # If the current state does not allow the
            # requested transition, preserve it.

            return current_state

        context.recovery_lifecycle_state = (
            next_state
        )

        # Keep the legacy status field synchronized.

        context.recovery_status = (
            next_state.value
        )

        self._record_recovery_event(
            case_id=context.case_id,
            from_state=current_state,
            to_state=next_state,
            event=event,
            reason=reason,
        )

        return next_state

    # --------------------------------------------------
    # Payment verification lifecycle
    # --------------------------------------------------

    def _apply_payment_verification_lifecycle(
        self,
        context: RecoveryContext,
        payment_result: PaymentStatusResult,
    ) -> None:

        current_state = (
            context.recovery_lifecycle_state
        )

        # --------------------------------------------------
        # 1. Payment verification must first enter the
        #    PAYMENT_VERIFICATION state.
        # --------------------------------------------------
        #
        # Example:
        #
        # PAYMENT_PENDING
        #       ↓ verify_payment
        # PAYMENT_VERIFICATION
        #
        # We do this before interpreting the provider's
        # final status.

        if (
            current_state
            == RecoveryLifecycleState.PAYMENT_PENDING
        ):

            verification_state = (
                self._transition_recovery_lifecycle(
                    context=context,
                    event="verify_payment",
                    reason=(
                        "Payment status verification "
                        "requested from the payment provider."
                    ),
                )
            )

            current_state = verification_state

        # --------------------------------------------------
        # 2. Provider verified payment as PAID
        # --------------------------------------------------

        if (
            payment_result.status
            == PaymentStatus.PAID
        ):

            self._transition_recovery_lifecycle(
                context=context,
                event="payment_verified_paid",
                reason=(
                    "Payment provider verified "
                    "the recovery payment as paid."
                ),
            )

            return

        # --------------------------------------------------
        # 3. Provider says payment is still PENDING
        # --------------------------------------------------

        if (
            payment_result.status
            == PaymentStatus.PENDING
        ):

            self._transition_recovery_lifecycle(
                context=context,
                event="payment_verified_pending",
                reason=(
                    "Payment provider verified "
                    "the payment as still pending."
                ),
            )

            return

        # --------------------------------------------------
        # 4. Provider verified payment as FAILED
        # --------------------------------------------------

        if (
            payment_result.status
            == PaymentStatus.FAILED
        ):

            self._transition_recovery_lifecycle(
                context=context,
                event="payment_verified_failed",
                reason=(
                    "Payment provider verified "
                    "the payment as failed."
                ),
            )

            return

        # --------------------------------------------------
        # 5. NOT_FOUND / provider unavailable
        # --------------------------------------------------
        #
        # Never mark the case as recovered when payment
        # cannot be verified.
        #
        # We intentionally leave the lifecycle unchanged.

    # --------------------------------------------------
    # Process customer message
    # --------------------------------------------------

    def process_message(
        self,
        session: ConversationSession,
        context: RecoveryContext,
        customer_message: str,
        case: Case | None = None,
        customer_consented: bool = False,
    ) -> dict:

        # --------------------------------------------------
        # 1. Store customer message
        # --------------------------------------------------

        session.add_turn(
            role="customer",
            content=customer_message,
        )

        # --------------------------------------------------
        # 2. Understand customer intent
        # --------------------------------------------------

        intent_result = (
            self.intent_classifier.classify(
                customer_message
            )
        )

        # --------------------------------------------------
        # 3. Apply customer-response guardrail
        # --------------------------------------------------

        customer_guardrail = (
            self.guardrail_agent.check_customer_intent(
                intent_result.intent
            )
        )

        # --------------------------------------------------
        # 4. Determine conversation state
        # --------------------------------------------------

        session.state = transition_state(
            session.state,
            intent_result.intent,
        )

        # --------------------------------------------------
        # 5. Determine action
        # --------------------------------------------------

        action = determine_action(
            intent_result.intent
        )

        # --------------------------------------------------
        # 6. Execute external action
        # --------------------------------------------------

        execution_result = None

        if (
            customer_guardrail.allowed
            and self.action_executor is not None
            and case is not None
            and action != AgentAction.NONE
        ):

            action_consent = (
                customer_consented
            )

            # A direct payment-link request is itself
            # an explicit customer request.
            if (
                action
                == AgentAction.CREATE_PAYMENT_LINK
            ):
                action_consent = True

            execution_result = (
                self.action_executor.execute(
                    action=action,
                    case=case,
                    customer_consented=(
                        action_consent
                    ),
                    context=context,
                )
            )

        # --------------------------------------------------
        # 7. Apply payment verification to recovery
        #    lifecycle
        # --------------------------------------------------

        if isinstance(
            execution_result,
            PaymentStatusResult,
        ):

            self._apply_payment_verification_lifecycle(
                context=context,
                payment_result=execution_result,
            )

        # --------------------------------------------------
        # 8. Build response prompt
        # --------------------------------------------------

        prompt = build_voice_prompt(
            context=context,
            customer_message=customer_message,
            action=action,
            execution_result=execution_result,
        )

        prompt += f"""

CURRENT CONVERSATION STATE:
{session.state.value}

RECOVERY LIFECYCLE STATE:
{context.recovery_lifecycle_state.value}

CUSTOMER INTENT:
{intent_result.intent.value}

CUSTOMER GUARDRAIL:
allowed: {customer_guardrail.allowed}
requires_human_review: {
    customer_guardrail.requires_human_review
}
reason: {customer_guardrail.reason}

CONVERSATION HISTORY:
"""

        for turn in session.turns:

            prompt += (
                f"\n{turn.role}: "
                f"{turn.content}"
            )

        # --------------------------------------------------
        # 9. Include external execution outcome
        # --------------------------------------------------

        if execution_result is not None:

            if getattr(
                execution_result,
                "payment_url",
                None,
            ):

                prompt += (
                    f"\npayment_url: "
                    f"{execution_result.payment_url}\n"
                )

            if isinstance(
                execution_result,
                PaymentStatusResult,
            ):

                prompt += (
                    f"payment_status: "
                    f"{execution_result.status.value}\n"
                )

                prompt += (
                    f"payment_status_message: "
                    f"{execution_result.message}\n"
                )

                if (
                    execution_result.amount
                    is not None
                ):

                    prompt += (
                        f"verified_amount: "
                        f"{execution_result.amount}\n"
                    )

        # --------------------------------------------------
        # 10. Generate agent response
        # --------------------------------------------------

        response_text = self.llm.generate(
            prompt
        )

        # --------------------------------------------------
        # 11. Store agent response
        # --------------------------------------------------

        session.add_turn(
            role="agent",
            content=response_text,
        )

        # --------------------------------------------------
        # 12. Audit conversation
        # --------------------------------------------------

        self._audit_conversation(
            case_id=context.case_id,
            customer_message=(
                customer_message
            ),
            intent_result=intent_result,
            action=action,
            execution_result=(
                execution_result
            ),
            response_text=response_text,
        )

        # --------------------------------------------------
        # 13. Return result
        # --------------------------------------------------

        return {
            "intent": intent_result,
            "state": session.state,
            "action": action,
            "execution_result": (
                execution_result
            ),
            "response_text": response_text,
            "turn_count": (
                session.turn_count
            ),
            "customer_guardrail": (
                customer_guardrail
            ),
            "recovery_lifecycle_state": (
                context.recovery_lifecycle_state
            ),
        }