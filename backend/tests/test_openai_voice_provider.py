from app.providers.llm.openai_voice_provider import OpenAIVoiceProvider


def test_openai_voice_provider_has_required_methods():
    provider = OpenAIVoiceProvider.__new__(
        OpenAIVoiceProvider
    )

    assert hasattr(provider, "generate")
    assert hasattr(provider, "generate_json")