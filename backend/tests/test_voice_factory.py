from app.providers.llm.openai_voice_provider import OpenAIVoiceProvider
from app.providers.voice_factory import create_voice_llm
from app.providers.llm.gemini_voice_provider import (
    GeminiVoiceProvider,
)

def test_factory_creates_openai_voice_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.voice_factory.settings.voice_llm_provider",
        "openai",
    )

    provider = create_voice_llm()

    assert isinstance(provider, OpenAIVoiceProvider)

def test_factory_creates_gemini_voice_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.voice_factory.settings.voice_llm_provider",
        "gemini",
    )

    provider = create_voice_llm()

    assert isinstance(
        provider,
        GeminiVoiceProvider,
    )    