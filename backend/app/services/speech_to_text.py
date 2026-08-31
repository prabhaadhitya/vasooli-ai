from pathlib import Path

from faster_whisper import WhisperModel


class SpeechToTextService:
    def __init__(self, model_size: str = "small"):
        self.model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8",
        )

    def transcribe(self, audio_path: str | Path) -> str:
        segments, _ = self.model.transcribe(
            str(audio_path),
            language="hi",
        )

        return " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()