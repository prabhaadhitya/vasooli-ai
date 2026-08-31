from app.models.voice_intent import (
    CustomerIntent,
    IntentResult,
)


def test_customer_intent_model():
    result = IntentResult(
        intent=CustomerIntent.CONFIRMS_PAYMENT,
        confidence=0.95,
        reasoning="Customer explicitly agrees to make the payment now.",
    )

    assert result.intent == CustomerIntent.CONFIRMS_PAYMENT
    assert result.confidence == 0.95