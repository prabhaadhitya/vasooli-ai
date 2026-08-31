from app.config import settings
from app.core.interfaces.diagnosis_llm import DiagnosisLLM
from app.providers.llm.groq_provider import GroqDiagnosisProvider
from app.providers.stt.sarvam_provider import SarvamSTTProvider
from app.providers.stt.deepgram_provider import DeepgramFluxProvider


def create_diagnosis_llm() -> DiagnosisLLM:
    provider = settings.diagnosis_llm_provider.lower()

    if provider == "groq":
        return GroqDiagnosisProvider()

    raise ValueError(
        f"Unsupported diagnosis LLM provider: {provider}"
    )

def create_stt_provider():
    provider = settings.stt_provider.lower()

    if provider == "sarvam":
        return SarvamSTTProvider()

    if provider == "deepgram":
        return DeepgramFluxProvider()

    raise ValueError(
        f"Unsupported STT provider: {provider}"
    )