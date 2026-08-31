from app.config import settings
from app.core.interfaces.intent_classifier import IntentClassifier
from app.providers.llm.gemini_voice_provider import (
    GeminiVoiceProvider,
)
from app.services.intent_classifier import (
    GeminiIntentClassifier,
)


def create_intent_classifier() -> IntentClassifier:
    provider = settings.voice_llm_provider.lower()

    if provider == "gemini":
        llm = GeminiVoiceProvider()
        return GeminiIntentClassifier(llm)

    raise ValueError(
        f"Unsupported intent classifier provider: {provider}"
    )