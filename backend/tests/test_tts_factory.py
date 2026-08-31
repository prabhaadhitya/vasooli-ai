from app.providers.tts.elevenlabs_provider import (
    ElevenLabsTTSProvider,
)
from app.providers.tts_factory import create_tts_provider
from app.providers.tts.sarvam_provider import SarvamTTSProvider


def test_factory_creates_elevenlabs_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.tts_factory.settings.tts_provider",
        "elevenlabs",
    )

    provider = create_tts_provider()

    assert isinstance(
        provider,
        ElevenLabsTTSProvider,
    )

def test_factory_creates_sarvam_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.tts_factory.settings.tts_provider",
        "sarvam",
    )

    provider = create_tts_provider()

    assert isinstance(
        provider,
        SarvamTTSProvider,
    )