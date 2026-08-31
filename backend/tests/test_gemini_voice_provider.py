from app.providers.llm.gemini_voice_provider import (
    GeminiVoiceProvider,
)


def test_gemini_voice_provider_has_required_methods():
    provider = GeminiVoiceProvider.__new__(
        GeminiVoiceProvider
    )

    assert hasattr(provider, "generate")
    assert hasattr(provider, "generate_json")