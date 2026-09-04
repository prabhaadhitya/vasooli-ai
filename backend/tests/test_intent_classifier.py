from app.models.voice_intent import CustomerIntent
from app.services.intent_classifier import (
    GeminiIntentClassifier,
)


class FakeVoiceLLM:

    def __init__(self, intent="confirms_payment"):
        self.intent = intent

    def generate_json(self, prompt, schema):
        if self.intent == "payment_already_made":
            return {
                "intent": "payment_already_made",
                "confidence": 0.99,
                "reasoning": (
                    "Customer says the payment "
                    "has already been made."
                ),
            }

        return {
            "intent": "confirms_payment",
            "confidence": 0.98,
            "reasoning": (
                "Customer explicitly says they will make "
                "the payment now."
            ),
        }


def test_intent_classifier():

    classifier = GeminiIntentClassifier(
        FakeVoiceLLM()
    )

    result = classifier.classify(
        "Haan ji, main abhi payment kar deta hoon."
    )

    assert result.intent == (
        CustomerIntent.CONFIRMS_PAYMENT
    )

    assert result.confidence == 0.98


def test_intent_classifier_detects_payment_already_made():

    classifier = GeminiIntentClassifier(
        FakeVoiceLLM(
            intent="payment_already_made"
        )
    )

    result = classifier.classify(
        "Haan ji, maine payment kar diya hai."
    )

    assert result.intent == (
        CustomerIntent.PAYMENT_ALREADY_MADE
    )

    assert result.confidence == 0.99


def test_intent_classifier_provider_failure():
    from unittest.mock import MagicMock
    from app.core.interfaces.voice_llm import VoiceLLM

    mock_llm = MagicMock(spec=VoiceLLM)
    mock_llm.generate_json.side_effect = Exception("Rate limit 429")

    classifier = GeminiIntentClassifier(mock_llm)

    result = classifier.classify("I already paid")

    assert result.intent == CustomerIntent.UNKNOWN
    assert result.confidence == 0.0
    assert "LLM provider unavailable" in result.reasoning
    assert "Rate limit 429" in result.reasoning
    mock_llm.generate_json.assert_called_once()