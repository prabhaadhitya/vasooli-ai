from app.agents.factory import create_voice_agent
from app.agents.voice_agent import VoiceRecoveryAgent


def test_voice_agent_factory(monkeypatch):
    monkeypatch.setattr(
        "app.agents.factory.create_voice_llm",
        lambda: object(),
    )

    agent = create_voice_agent()

    assert isinstance(agent, VoiceRecoveryAgent)