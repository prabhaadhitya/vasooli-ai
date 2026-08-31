from pathlib import Path

from elevenlabs.client import ElevenLabs

from app.config import settings
from app.core.interfaces.tts import TTSProvider


class ElevenLabsTTSProvider(TTSProvider):

    def __init__(self):
        if not settings.elevenlabs_api_key:
            raise ValueError(
                "ELEVENLABS_API_KEY is not configured."
            )

        if not settings.elevenlabs_voice_id:
            raise ValueError(
                "ELEVENLABS_VOICE_ID is not configured."
            )

        self.client = ElevenLabs(
            api_key=settings.elevenlabs_api_key
        )

        self.model = settings.tts_model
        self.voice_id = settings.elevenlabs_voice_id

    def synthesize(
        self,
        text: str,
        output_path: str | Path,
    ) -> Path:

        output_path = Path(output_path)

        audio = self.client.text_to_speech.convert(
            text=text,
            voice_id=self.voice_id,
            model_id=self.model,
            output_format="mp3_44100_128",
        )

        with open(output_path, "wb") as audio_file:
            for chunk in audio:
                audio_file.write(chunk)

        return output_path