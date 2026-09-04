from app.agents.guardrails import GuardrailAgent, GuardrailResult
from app.core.interfaces.intent_classifier import IntentClassifier
from app.core.interfaces.voice_llm import VoiceLLM
from app.models.agent_action import AgentAction
from app.models.case import Case
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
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
import logging
from app.services.voice_prompt import build_voice_prompt


logger = logging.getLogger(__name__)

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
        context: RecoveryContext,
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

            audit_id = self.audit_logger.log_conversation(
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
                causation_id=context.audit_id,
            )
            
            context.audit_id = audit_id

        except Exception as e:
            # Audit must never break the
            # customer conversation.
            logger.warning(f"Audit logging failed (non-fatal): {e}")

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

        except Exception as e:
            # Lifecycle audit must never break
            # the customer conversation.
            logger.warning(f"Audit logging failed (non-fatal): {e}")

    # --------------------------------------------------
    # Recovery lifecycle transition
    # --------------------------------------------------

    def _prepare_conversation_lifecycle(
        self,
        context: RecoveryContext,
        action: AgentAction,
    ) -> None:

        current_state = (
            context.recovery_lifecycle_state
        )

        # A conversation can begin from a newly-created
        # manual case.
        if (
            current_state
            == RecoveryLifecycleState.NEW
        ):
            self._transition_recovery_lifecycle(
                context=context,
                event="conversation_started",
                reason=(
                    "Customer conversation started "
                    "for the recovery case."
                ),
            )

            current_state = (
                context.recovery_lifecycle_state
            )

        # Customer claims that payment has already
        # been completed. This does NOT mean the payment
        # is recovered. It only requests verification.
        if (
            action
            == AgentAction.CHECK_PAYMENT_STATUS
            and current_state
            == RecoveryLifecycleState.IN_CONVERSATION
        ):
            self._transition_recovery_lifecycle(
                context=context,
                event="payment_claimed",
                reason=(
                    "Customer claimed that the "
                    "payment was already completed."
                ),
            )

            return

        # Customer explicitly commits to making payment.
        if (
            action
            == AgentAction.RECORD_PAYMENT_COMMITMENT
            and current_state
            == RecoveryLifecycleState.IN_CONVERSATION
        ):
            self._transition_recovery_lifecycle(
                context=context,
                event="payment_commitment",
                reason=(
                    "Customer confirmed a commitment "
                    "to complete payment."
                )
            )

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

        if (
            next_state == RecoveryLifecycleState.RECOVERED
            and self.audit_logger is not None
        ):
            try:
                settlement_id = self.audit_logger.log_action(
                    case_id=context.case_id,
                    action_taken="verified_settlement",
                    action_outcome=context.payment_link_id or "verified",
                    causation_id=context.audit_id,
                )
                context.audit_id = settlement_id
            except Exception as e:
                logger.warning(f"Audit logging failed (non-fatal): {e}")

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
        
        if (payment_result.status == PaymentStatus.NOT_FOUND):
            self._transition_recovery_lifecycle(
                context=context,
                event="payment_verified_pending",
                reason="Payment could not be verified; returning to pending state."
            )
            return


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
        #
        # A disputed or declined session is terminal for
        # automated recovery. A later customer message must
        # NOT reopen the recovery flow.
        #
        # This is intentionally checked using the PREVIOUS
        # session state before transition_state() is called.
        # --------------------------------------------------

        session_recovery_blocked = (
            session.state
            in {
                ConversationState.DISPUTED,
                ConversationState.DECLINED,
            }
        )

        if session_recovery_blocked:

            customer_guardrail = GuardrailResult(
                allowed=False,
                requires_human_review=(
                    session.state
                    == ConversationState.DISPUTED
                ),
                reason=(
                    "Automated recovery is blocked because "
                    "this conversation was previously "
                    "disputed."
                    if session.state
                    == ConversationState.DISPUTED
                    else
                    "Automated recovery is blocked because "
                    "the customer previously declined."
                ),
            )

        else:

            customer_guardrail = (
                self.guardrail_agent.check_customer_intent(
                    intent_result.intent
                )
            )

        # --------------------------------------------------
        # 4. Determine conversation state
        # --------------------------------------------------

        if not session_recovery_blocked:

            session.state = transition_state(
                session.state,
                intent_result.intent,
            )

        # --------------------------------------------------
        # 5. Determine action
        # --------------------------------------------------

        if session_recovery_blocked:

            action = AgentAction.NONE

        else:

            action = determine_action(
                intent_result.intent
            )

        # --------------------------------------------------
        # 5.1 Synchronize recovery lifecycle with the
        #     conversation action.
        # --------------------------------------------------

        self._prepare_conversation_lifecycle(
            context=context,
            action=action,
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
        # 7.1 Payment-link creation lifecycle
        # --------------------------------------------------

        if (
            execution_result is not None
            and getattr(
                execution_result,
                "status",
                None,
            ) == "executed"
            and getattr(
                execution_result,
                "payment_url",
                None,
            ) is not None
            and context.recovery_lifecycle_state
            in {
                RecoveryLifecycleState.IN_CONVERSATION,
                RecoveryLifecycleState.PAYMENT_COMMITMENT,
                RecoveryLifecycleState.CUSTOMER_RESPONSE,
            }
        ):

            self._transition_recovery_lifecycle(
                context=context,
                event="payment_link_created",
                reason=(
                    "Razorpay payment link was "
                    "successfully created."
                ),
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
            context=context,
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