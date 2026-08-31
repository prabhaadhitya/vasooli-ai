from app.providers.stt.deepgram_provider import (
    DeepgramFluxProvider,
)


def test_deepgram_provider_has_transcribe_method():
    provider = DeepgramFluxProvider.__new__(
        DeepgramFluxProvider
    )

    assert hasattr(provider, "transcribe")