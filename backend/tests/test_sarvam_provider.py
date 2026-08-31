from app.providers.stt.sarvam_provider import SarvamSTTProvider


def test_sarvam_provider_has_transcribe_method():
    provider = SarvamSTTProvider.__new__(
        SarvamSTTProvider
    )

    assert hasattr(provider, "transcribe")