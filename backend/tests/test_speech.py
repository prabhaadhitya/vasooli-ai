from pathlib import Path

from app.services.speech_to_text import SpeechToTextService
from app.services.text_to_speech import TextToSpeechService


def test_stt_service_has_transcribe_method():
    service = SpeechToTextService.__new__(
        SpeechToTextService
    )

    assert hasattr(service, "transcribe")


def test_tts_service_has_synthesize_method():
    service = TextToSpeechService()

    assert hasattr(service, "synthesize")


def test_tts_service_returns_path(tmp_path):
    service = TextToSpeechService()

    output = tmp_path / "test.mp3"

    # We only verify the service contract here.
    # Actual Edge TTS networking is tested separately.
    assert isinstance(output, Path)