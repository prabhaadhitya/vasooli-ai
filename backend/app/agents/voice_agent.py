from dataclasses import dataclass

from app.core.interfaces.voice_llm import VoiceLLM


@dataclass
class VoiceResponse:
    case_id: str
    status: str
    response_text: str
    customer_intent: str
    consent_granted: bool
    escalate: bool


class VoiceRecoveryAgent:
    def __init__(self, llm_client: VoiceLLM):
        self.llm_client = llm_client

    def respond(
        self,
        case_id: str,
        customer_message: str,
        amount: float,
    ) -> VoiceResponse:

        prompt = f"""
                  You are Vasooli AI, a polite Indian payment recovery assistant.

                  Speak naturally in simple Hinglish.

                  Customer's outstanding amount: ₹{amount}

                  Customer said:
                  "{customer_message}"

                  Determine the customer's intent.

                  Allowed intents:
                  - retry_now
                  - reschedule
                  - promise_to_pay
                  - declined
                  - dispute
                  - unclear

                  Rules:
                  1. Never pressure the customer.
                  2. If the customer declines, respect the decision.
                  3. If the customer disputes the payment, escalate to a human.
                  4. Only mark consent_granted true when the customer clearly agrees
                    to proceed with payment recovery.
                  5. If the intent is unclear, ask a simple clarification question.
                  6. Keep the response short and conversational.

                  Return:
                  - customer_intent
                  - consent_granted
                  - escalate
                  - response_text
                  """

        schema = {
            "type": "object",
            "properties": {
                "customer_intent": {
                    "type": "string",
                    "enum": [
                        "retry_now",
                        "reschedule",
                        "promise_to_pay",
                        "declined",
                        "dispute",
                        "unclear",
                    ],
                },
                "consent_granted": {
                    "type": "boolean",
                },
                "escalate": {
                    "type": "boolean",
                },
                "response_text": {
                    "type": "string",
                },
            },
            "required": [
                "customer_intent",
                "consent_granted",
                "escalate",
                "response_text",
            ],
            "additionalProperties": False,
        }

        result = self.llm_client.generate_json(
            prompt,
            schema,
        )

        return VoiceResponse(
            case_id=case_id,
            status="completed",
            response_text=result["response_text"],
            customer_intent=result["customer_intent"],
            consent_granted=result["consent_granted"],
            escalate=result["escalate"],
        )