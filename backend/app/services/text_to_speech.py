import asyncio
from pathlib import Path

import edge_tts


class TextToSpeechService:
    def __init__(
        self,
        voice: str = "hi-IN-SwaraNeural",
    ):
        self.voice = voice

    def synthesize(
        self,
        text: str,
        output_path: str | Path,
    ) -> Path:

        output_path = Path(output_path)

        asyncio.run(
            self._synthesize(text, output_path)
        )

        return output_path

    async def _synthesize(
        self,
        text: str,
        output_path: Path,
    ):
        communicate = edge_tts.Communicate(
            text=text,
            voice=self.voice,
        )

        await communicate.save(str(output_path))