import json

from google import genai
from google.genai import types

from app.config import settings
from app.core.interfaces.voice_llm import VoiceLLM


class GeminiVoiceProvider(VoiceLLM):

    def __init__(self):
        if not settings.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured."
            )

        self.client = genai.Client(
            api_key=settings.gemini_api_key
        )

        self.model = settings.voice_llm_model

    def generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True
                )
            ),
        )

        return response.text

    def generate_json(
        self,
        prompt: str,
        schema: dict,
    ) -> dict:

        gemini_schema = self._convert_schema(schema)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=gemini_schema,
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True
                ),
            ),
        )

        return json.loads(response.text)

    @staticmethod
    def _convert_schema(schema: dict) -> dict:
        """
        Convert our provider-neutral JSON schema into
        a Gemini-compatible response schema.

        Gemini does not accept JSON Schema fields such as
        additionalProperties.
        """

        if not isinstance(schema, dict):
            return schema

        converted = {}

        for key, value in schema.items():

            if key == "additionalProperties":
                continue

            if key == "properties":
                converted[key] = {
                    property_name:
                    GeminiVoiceProvider._convert_schema(
                        property_schema
                    )
                    for property_name, property_schema
                    in value.items()
                }

            elif key == "items":
                converted[key] = (
                    GeminiVoiceProvider._convert_schema(value)
                )

            else:
                converted[key] = value

        return converted