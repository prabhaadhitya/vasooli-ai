from app.services.llm_client import LLMClient


class FakeLLMProvider:
    def generate(self, prompt: str) -> str:
        return "test response"

    def generate_json(
        self,
        prompt: str,
        schema: dict,
    ) -> dict:
        return {
            "result": "test"
        }


def test_generate():
    client = LLMClient(FakeLLMProvider())

    result = client.generate("Hello")

    assert result == "test response"


def test_generate_json():
    client = LLMClient(FakeLLMProvider())

    result = client.generate_json(
        "Classify this",
        {},
    )

    assert result["result"] == "test"