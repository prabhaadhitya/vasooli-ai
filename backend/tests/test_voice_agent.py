from app.agents.voice_agent import VoiceRecoveryAgent


class FakeLLMClient:
    def __init__(self, response):
        self.response = response

    def generate_json(self, prompt, schema):
        return self.response


def test_voice_agent_handles_retry_consent():
    llm = FakeLLMClient(
        {
            "customer_intent": "retry_now",
            "consent_granted": True,
            "escalate": False,
            "response_text": "Bilkul, main payment link bhej deta hoon.",
        }
    )

    agent = VoiceRecoveryAgent(llm)

    result = agent.respond(
        case_id="CASE-TEST",
        customer_message="Haan, abhi payment kar deta hoon.",
        amount=5000,
    )

    assert result.customer_intent == "retry_now"
    assert result.consent_granted is True
    assert result.escalate is False


def test_voice_agent_respects_decline():
    llm = FakeLLMClient(
        {
            "customer_intent": "declined",
            "consent_granted": False,
            "escalate": False,
            "response_text": "Theek hai, main aapko dobara contact nahi karunga.",
        }
    )

    agent = VoiceRecoveryAgent(llm)

    result = agent.respond(
        case_id="CASE-TEST",
        customer_message="Nahi, mujhe payment nahi karna.",
        amount=5000,
    )

    assert result.customer_intent == "declined"
    assert result.consent_granted is False


def test_voice_agent_escalates_dispute():
    llm = FakeLLMClient(
        {
            "customer_intent": "dispute",
            "consent_granted": False,
            "escalate": True,
            "response_text": "Main is matter ko human support team ko escalate karta hoon.",
        }
    )

    agent = VoiceRecoveryAgent(llm)

    result = agent.respond(
        case_id="CASE-TEST",
        customer_message="Maine ye payment ki hi nahi.",
        amount=5000,
    )

    assert result.customer_intent == "dispute"
    assert result.escalate is True