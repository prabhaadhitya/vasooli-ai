from app.core.interfaces.diagnosis_llm import DiagnosisLLM


class LLMClient:
    def __init__(self, provider: DiagnosisLLM):
        self.provider = provider

    def generate(self, prompt: str) -> str:
        return self.provider.generate(prompt)

    def generate_json(
        self,
        prompt: str,
        schema: dict,
    ) -> dict:
        return self.provider.generate_json(
            prompt,
            schema,
        )