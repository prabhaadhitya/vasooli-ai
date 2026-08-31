from app.providers.llm.groq_provider import GroqDiagnosisProvider


def test_groq_provider_implements_diagnosis_interface():
    provider = GroqDiagnosisProvider.__new__(
        GroqDiagnosisProvider
    )

    assert hasattr(provider, "generate")
    assert hasattr(provider, "generate_json")