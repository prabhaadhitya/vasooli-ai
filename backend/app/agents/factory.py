from app.agents.voice_agent import VoiceRecoveryAgent
from app.providers.voice_factory import create_voice_llm


def create_voice_agent() -> VoiceRecoveryAgent:
    voice_llm = create_voice_llm()

    return VoiceRecoveryAgent(
        voice_llm
    )