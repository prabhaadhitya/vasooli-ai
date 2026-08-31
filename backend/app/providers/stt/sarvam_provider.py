from pathlib import Path

from sarvamai import SarvamAI

from app.config import settings
from app.core.interfaces.stt import STTProvider


class SarvamSTTProvider(STTProvider):

    def __init__(self):
        if not settings.sarvam_api_key:
            raise ValueError(
                "SARVAM_API_KEY is not configured."
            )

        self.client = SarvamAI(
            api_subscription_key=settings.sarvam_api_key
        )

        self.model = settings.stt_model

    def transcribe(
        self,
        audio_path: str | Path,
    ) -> str:

        audio_path = Path(audio_path)

        with open(audio_path, "rb") as audio_file:
            response = self.client.speech_to_text.transcribe(
                file=audio_file,
                model=self.model,
            )

        return response.transcript