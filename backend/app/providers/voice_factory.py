from app.config import settings
from app.core.interfaces.voice_llm import VoiceLLM

from app.providers.llm.openai_voice_provider import (
    OpenAIVoiceProvider,
)
from app.providers.llm.gemini_voice_provider import (
    GeminiVoiceProvider,
)


def create_voice_llm() -> VoiceLLM:
    provider = settings.voice_llm_provider.lower()

    if provider == "gemini":
        return GeminiVoiceProvider()

    if provider == "openai":
        return OpenAIVoiceProvider()

    raise ValueError(
        f"Unsupported voice LLM provider: {provider}"
    )