from app.core.interfaces.intent_classifier import IntentClassifier
from app.core.interfaces.voice_llm import VoiceLLM
from app.models.voice_intent import CustomerIntent, IntentResult


INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {
            "type": "string",
            "enum": [
                "confirms_payment",
                "payment_already_made",
                "wants_payment_link",
                "needs_more_time",
                "cannot_pay",
                "disputes_payment",
                "asks_why",
                "declines",
                "unknown",
            ],
        },
        "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "reasoning": {
            "type": "string",
        },
    },
    "required": [
        "intent",
        "confidence",
        "reasoning",
    ],
    "additionalProperties": False,
}


INTENT_PROMPT = """
You are the customer-intent classifier for Vasooli AI,
an AI payment recovery system.

Classify ONLY the customer's latest message.

Available intents:

- confirms_payment:
  Customer clearly agrees to make or complete payment now
  or shortly.

  Examples:
  - "Haan ji, main abhi payment kar deta hoon."
  - "I'll pay now."
  - "Theek hai, payment kar deta hoon."

- payment_already_made:
  Customer claims that they have already made or completed
  the payment.

  Examples:
  - "Maine payment kar diya."
  - "Payment already ho gaya hai."
  - "I already paid."
  - "Maine abhi payment kiya hai."

  IMPORTANT:
  This intent means the customer CLAIMS the payment was already
  made. It does NOT mean that the payment is verified.

- wants_payment_link:
  Customer asks for a payment link or asks how to pay.

  Examples:
  - "Payment link bhej dijiye."
  - "Link send karo."
  - "How can I pay?"

- needs_more_time:
  Customer wants to pay later or asks for additional time.

- cannot_pay:
  Customer says they currently cannot make the payment.

- disputes_payment:
  Customer says the payment, amount, transaction, or debt is incorrect
  or disputes that they owe it.

- asks_why:
  Customer asks why they are being contacted or why payment is required.

- declines:
  Customer explicitly refuses to make the payment.

- unknown:
  The intent cannot be reliably determined.

Important:

1. Classify the customer's intent, not the agent's desired outcome.
2. Do not infer an intent that is not supported by the message.
3. If the customer says they WILL pay now, use confirms_payment.
4. If the customer says they ALREADY paid, use payment_already_made.
5. Do not treat a payment claim as proof that the payment succeeded.
6. Return exactly one intent.
7. Confidence must be between 0 and 1.
8. Keep reasoning concise.
"""


class GeminiIntentClassifier(IntentClassifier):

    def __init__(self, llm: VoiceLLM):
        self.llm = llm

    def classify(
        self,
        customer_message: str,
    ) -> IntentResult:

        prompt = f"""
{INTENT_PROMPT}

CUSTOMER MESSAGE:
{customer_message}
"""

        try:
            result = self.llm.generate_json(
                prompt,
                INTENT_SCHEMA,
            )
            return IntentResult.model_validate(result)
        except Exception as e:
            return IntentResult(
                intent=CustomerIntent.UNKNOWN,
                confidence=0.0,
                reasoning=f"LLM provider unavailable: {str(e)}",
            )