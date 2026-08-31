from app.providers.factory import create_stt_provider
from app.providers.stt.sarvam_provider import SarvamSTTProvider


def test_factory_creates_sarvam_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.factory.settings.stt_provider",
        "sarvam",
    )

    provider = create_stt_provider()

    assert isinstance(provider, SarvamSTTProvider)