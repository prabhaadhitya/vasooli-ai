from app.providers.tts.sarvam_provider import SarvamTTSProvider


def test_sarvam_tts_provider_has_synthesize_method():
    provider = SarvamTTSProvider.__new__(
        SarvamTTSProvider
    )

    assert hasattr(provider, "synthesize")