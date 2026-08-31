import json

from groq import Groq

from app.config import settings
from app.core.interfaces.diagnosis_llm import DiagnosisLLM


class GroqDiagnosisProvider(DiagnosisLLM):

    def __init__(self):
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        self.client = Groq(
            api_key=settings.groq_api_key
        )

        self.model = settings.diagnosis_llm_model

    def generate(self, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            temperature=0,
        )

        return response.choices[0].message.content or ""

    def generate_json(
        self,
        prompt: str,
        schema: dict,
    ) -> dict:

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            temperature=0,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "vasooli_response",
                    "strict": True,
                    "schema": schema,
                },
            },
        )

        content = response.choices[0].message.content or "{}"

        return json.loads(content)