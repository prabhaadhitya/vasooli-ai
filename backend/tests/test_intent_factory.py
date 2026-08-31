from app.providers.intent_factory import (
    create_intent_classifier,
)
from app.services.intent_classifier import (
    GeminiIntentClassifier,
)


def test_factory_creates_gemini_intent_classifier(
    monkeypatch,
):
    monkeypatch.setattr(
        "app.providers.intent_factory.settings.voice_llm_provider",
        "gemini",
    )

    classifier = create_intent_classifier()

    assert isinstance(
        classifier,
        GeminiIntentClassifier,
    )