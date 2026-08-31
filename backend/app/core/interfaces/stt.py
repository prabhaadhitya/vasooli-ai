from abc import ABC, abstractmethod
from pathlib import Path


class STTProvider(ABC):

    @abstractmethod
    def transcribe(
        self,
        audio_path: str | Path,
    ) -> str:
        pass