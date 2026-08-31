import asyncio
from pathlib import Path

from deepgram import AsyncDeepgramClient
from deepgram.core.events import EventType

from app.config import settings
from app.core.interfaces.stt import STTProvider


class DeepgramFluxProvider(STTProvider):

    def __init__(self):
        if not settings.deepgram_api_key:
            raise ValueError(
                "DEEPGRAM_API_KEY is not configured."
            )

        self.api_key = settings.deepgram_api_key
        self.model = settings.stt_model

    def transcribe(
        self,
        audio_path: str | Path,
    ) -> str:
        return asyncio.run(
            self._transcribe(audio_path)
        )

    async def _transcribe(
        self,
        audio_path: str | Path,
    ) -> str:

        client = AsyncDeepgramClient(
            api_key=self.api_key
        )

        transcripts: list[str] = []

        async with client.listen.v2.connect(
            model=self.model,
            encoding="linear16",
            sample_rate=16000,
            request_options={
                "additional_query_parameters": {
                    "language_hint": ["hi", "en"],
                }
            },
        ) as connection:

            def on_message(message):
                if getattr(message, "type", None) == "TurnInfo":
                    transcript = getattr(
                        message,
                        "transcript",
                        "",
                    )

                    if transcript:
                        transcripts.append(transcript)

            connection.on(
                EventType.MESSAGE,
                on_message,
            )

            audio = Path(audio_path).read_bytes()

            # Flux expects streaming audio.
            chunk_size = 16000 * 2 // 10  # ~100ms

            for start in range(
                0,
                len(audio),
                chunk_size,
            ):
                await connection.send_media(
                    audio[start:start + chunk_size]
                )

            await connection.send_close_stream()

        return " ".join(transcripts).strip()