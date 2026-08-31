from app.providers.tts.elevenlabs_provider import (
    ElevenLabsTTSProvider,
)


def test_elevenlabs_provider_has_synthesize_method():
    provider = ElevenLabsTTSProvider.__new__(
        ElevenLabsTTSProvider
    )

    assert hasattr(provider, "synthesize")