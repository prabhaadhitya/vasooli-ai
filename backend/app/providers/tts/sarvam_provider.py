import base64
from pathlib import Path

from sarvamai import SarvamAI

from app.config import settings
from app.core.interfaces.tts import TTSProvider


class SarvamTTSProvider(TTSProvider):

    def __init__(self):
        if not settings.sarvam_api_key:
            raise ValueError(
                "SARVAM_API_KEY is not configured."
            )

        self.client = SarvamAI(
            api_subscription_key=settings.sarvam_api_key
        )

        self.model = settings.tts_model

    def synthesize(
        self,
        text: str,
        output_path: str | Path,
    ) -> Path:

        output_path = Path(output_path)

        response = self.client.text_to_speech.convert(
            text=text,
            language_code="hi-IN",
            speaker=settings.sarvam_tts_speaker,
            model=self.model,
            output_audio_codec="mp3",
        )

        audio_data = base64.b64decode(
            response.audios[0]
        )

        output_path.write_bytes(audio_data)

        return output_path