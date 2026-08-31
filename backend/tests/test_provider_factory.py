from app.providers.factory import create_diagnosis_llm
from app.providers.llm.groq_provider import GroqDiagnosisProvider


def test_factory_creates_groq_provider(monkeypatch):
    monkeypatch.setattr(
        "app.providers.factory.settings.diagnosis_llm_provider",
        "groq",
    )

    provider = create_diagnosis_llm()

    assert isinstance(provider, GroqDiagnosisProvider)