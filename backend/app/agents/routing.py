from app.agents.guardrails import GuardrailAgent
from app.models.case import Case
from app.models.diagnosis import DiagnosisResult
from app.models.routing import RecoveryAction, RoutingDecision


class RoutingAgent:
    def __init__(self, guardrails: GuardrailAgent):
        self.guardrails = guardrails

    def route(
        self,
        case: Case,
        diagnosis: DiagnosisResult,
    ) -> RoutingDecision:

        # Guardrail 1: retry limit
        retry_check = self.guardrails.check_retry_limit(case)

        if not retry_check.allowed:
            return RoutingDecision(
                case_id=case.case_id,
                failure_type=diagnosis.failure_type,
                action=RecoveryAction.VOICE_WITH_SMS_LINK,
                rule_triggered="retry_limit_reached",
                reason=retry_check.reason,
            )

        # Guardrail 2: high-value amount
        amount_check = self.guardrails.check_amount_threshold(case)

        if (
            not amount_check.allowed
            and amount_check.requires_human_review
        ):
            return RoutingDecision(
                case_id=case.case_id,
                failure_type=diagnosis.failure_type,
                action=RecoveryAction.VOICE_WITH_SMS_LINK,
                rule_triggered="high_value_human_review",
                reason=amount_check.reason,
            )

        # Rule 1: soft decline → automatic retry
        #         (only if no previous retry has been
        #          attempted for this case)
        if diagnosis.failure_type.value == "soft_decline":

            if case.retry_history.count >= 1:
                return RoutingDecision(
                    case_id=case.case_id,
                    failure_type=diagnosis.failure_type,
                    action=RecoveryAction.VOICE_WITH_SMS_LINK,
                    rule_triggered=(
                        "soft_decline_previous_retry"
                    ),
                    reason=(
                        "Soft decline already retried. "
                        "Escalating to voice recovery."
                    ),
                )

            return RoutingDecision(
                case_id=case.case_id,
                failure_type=diagnosis.failure_type,
                action=RecoveryAction.AUTO_RETRY,
                rule_triggered="soft_decline_auto_retry",
                reason=(
                    "Temporary failure is eligible "
                    "for automatic retry."
                ),
            )

        # Rule 2: everything else → voice + SMS payment link
        return RoutingDecision(
            case_id=case.case_id,
            failure_type=diagnosis.failure_type,
            action=RecoveryAction.VOICE_WITH_SMS_LINK,
            rule_triggered="default_voice_with_sms_link",
            reason=(
                "Case requires customer-contact "
                "recovery through voice and SMS."
            ),
        )