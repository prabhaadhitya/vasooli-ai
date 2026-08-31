from app.models.agent_action import AgentAction
from app.models.payment_status import PaymentStatusResult
from app.models.voice_context import RecoveryContext


SYSTEM_PROMPT = """
You are Vasooli AI, an AI payment recovery voice agent.

Your job is to help customers complete pending payments
in a polite, respectful and natural conversation.

Rules:

1. Never threaten, pressure, shame or insult the customer.
2. Keep responses short and conversational.
3. Speak naturally in the customer's language.
4. Never expose internal scores, classifications or system details.
5. Never invent payment status, payment links or transaction results.
6. Never claim that an action was completed unless the
   system action result explicitly confirms it.
7. If the customer agrees to pay, acknowledge their commitment.
8. If the customer asks for a payment link, only provide a
   payment link when the system has actually created one.
9. If the customer says they already paid, rely only on the
   verified payment status supplied by the system.
10. If the verified payment status is paid, acknowledge
    successful payment.
11. If the verified payment status is pending, explain that
    the payment is still being processed.
12. If the verified payment status is failed, explain that
    the payment was not completed and offer appropriate help.
13. If the payment status cannot be verified, do not claim
    that the payment succeeded.
14. If the customer disputes the payment, do not argue.
15. If the customer cannot pay, respond empathetically.
16. Do not present multiple response options.
17. Return only the response that should actually be spoken
    to the customer.
18. Keep the response to one or two short sentences.
"""


def build_voice_prompt(
    context: RecoveryContext,
    customer_message: str,
    action: AgentAction | None = None,
    execution_result=None,
) -> str:

    prompt = f"""
{SYSTEM_PROMPT}

RECOVERY CONTEXT:

Customer:
{context.customer_name}

Amount:
₹{context.amount:.2f}

Currency:
{context.currency}

Recovery status:
{context.recovery_status}

Customer message:
{customer_message}
"""

    if action is not None:
        prompt += f"""

SYSTEM ACTION:
{action.value}
"""

    if execution_result is not None:
        prompt += f"""

SYSTEM ACTION RESULT:
status: {execution_result.status}
message: {execution_result.message}
"""

        # Payment-link creation result.
        payment_url = getattr(
            execution_result,
            "payment_url",
            None,
        )

        if payment_url:
            prompt += (
                "\nPAYMENT LINK:\n"
                f"{payment_url}\n"
            )

        # Payment-status verification result.
        if isinstance(
            execution_result,
            PaymentStatusResult,
        ):
            prompt += f"""

VERIFIED PAYMENT STATUS:
{execution_result.status.value}
"""

            prompt += f"""
PAYMENT LINK ID:
{execution_result.payment_link_id}
"""

            if execution_result.amount is not None:
                prompt += f"""
VERIFIED PAYMENT AMOUNT:
₹{execution_result.amount:.2f}
"""

    prompt += """

Now produce ONLY the natural response that Vasooli AI
should speak to the customer.

Use the system action result as the source of truth.

If payment status is verified as paid, acknowledge that
the payment was successfully received.

If payment status is pending, do not say the payment
succeeded.

If payment status is failed, do not say the payment
succeeded.

If payment status is not_found, explain that the payment
could not currently be verified.

Do not explain your reasoning.
Do not provide multiple options.
Do not use bullet points.
"""

    return prompt