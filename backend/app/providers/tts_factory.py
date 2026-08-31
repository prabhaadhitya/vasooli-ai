from app.config import settings
from app.core.interfaces.tts import TTSProvider
from app.providers.tts.elevenlabs_provider import ElevenLabsTTSProvider
from app.providers.tts.sarvam_provider import SarvamTTSProvider


def create_tts_provider() -> TTSProvider:
    provider = settings.tts_provider.lower()

    if provider == "elevenlabs":
        return ElevenLabsTTSProvider()

    if provider == "sarvam":
        return SarvamTTSProvider()

    raise ValueError(
        f"Unsupported TTS provider: {provider}"
    )