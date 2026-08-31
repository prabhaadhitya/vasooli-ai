import json

from openai import OpenAI

from app.config import settings
from app.core.interfaces.voice_llm import VoiceLLM


class OpenAIVoiceProvider(VoiceLLM):

    def __init__(self):
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")

        self.client = OpenAI(
            api_key=settings.openai_api_key
        )

        self.model = settings.voice_llm_model

    def generate(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            reasoning={
                "effort": "low"
            },
        )

        return response.output_text

    def generate_json(
        self,
        prompt: str,
        schema: dict,
    ) -> dict:

        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            reasoning={
                "effort": "low"
            },
            text={
                "format": {
                    "type": "json_schema",
                    "name": "vasooli_voice_response",
                    "strict": True,
                    "schema": schema,
                }
            },
        )

        return json.loads(response.output_text)