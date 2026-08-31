from pathlib import Path
from unittest import result

from app.models.case import Case, FailureType
from app.models.conversation import ConversationSession
from app.models.conversation_state import ConversationState
from app.models.voice_context import RecoveryContext
from app.models.voice_intent import (
    CustomerIntent,
    IntentResult,
)
from app.services.voice_pipeline import VoicePipeline


class FakeSTT:

    def transcribe(self, audio_path):

        return (
            "Haan ji, main abhi payment "
            "kar deta hoon."
        )


class FakeIntentClassifier:

    def classify(self, customer_message):

        return IntentResult(
            intent=(
                CustomerIntent.CONFIRMS_PAYMENT
            ),
            confidence=0.98,
            reasoning=(
                "Customer agrees to pay now."
            ),
        )


class FakeLLM:

    def generate(self, prompt):

        assert "confirms_payment" in prompt
        assert "record_payment_commitment" in prompt

        return (
            "Bilkul ji, shukriya. "
            "Payment kar dijiye."
        )


class FakeTTS:

    def synthesize(self, text, output_path):

        path = Path(output_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        path.write_bytes(b"fake-audio")

        return path

class FailingSTT:

    def transcribe(self, audio_path):
        raise RuntimeError(
            "STT provider unavailable"
        )


class FailingTTS:

    def synthesize(self, text, output_path):
        raise RuntimeError(
            "TTS provider unavailable"
        )


class FailingOrchestrator:

    def process_message(
        self,
        session,
        context,
        customer_message,
        case=None,
        customer_consented=False,
    ):
        raise RuntimeError(
            "LLM unavailable"
        )


def create_context():

    return RecoveryContext(
        case_id="CASE-TEST",
        customer_name="Test Customer",
        amount=5000,
        failure_type="soft_decline",
        urgency_score=60,
        value_score=70,
    )


def create_case():

    from datetime import datetime

    return Case(
        case_id="CASE-TEST",
        source="synthetic",
        amount=5000,
        customer_reference="CUSTOMER-TEST",
        failure_type=(
            FailureType.SOFT_DECLINE
        ),
        timestamp=datetime.now(),
    )


class FakeOrchestrator:

    def __init__(self):

        self.intent_classifier = (
            FakeIntentClassifier()
        )

        self.llm = FakeLLM()

    def process_message(
        self,
        session,
        context,
        customer_message,
        case=None,
        customer_consented=False,
    ):

        intent = (
            self.intent_classifier.classify(
                customer_message
            )
        )

        from app.models.agent_action import (
            AgentAction,
        )

        return {
            "intent": intent,
            "state": (
                ConversationState.PAYMENT_COMMITMENT
            ),
            "action": (
                AgentAction.RECORD_PAYMENT_COMMITMENT
            ),
            "execution_result": None,
            "response_text": (
                self.llm.generate(
                    "confirms_payment "
                    "record_payment_commitment"
                )
            ),
            "turn_count": 2,
        }


def test_voice_pipeline():

    pipeline = VoicePipeline(
        stt=FakeSTT(),
        tts=FakeTTS(),
        orchestrator=FakeOrchestrator(),
    )

    context = create_context()

    session = ConversationSession(
        session_id="SESSION-TEST",
        case_id="CASE-TEST",
        state=(
            ConversationState.DISCUSSING_PAYMENT
        ),
    )

    result = pipeline.process(
        "input.wav",
        "output.mp3",
        context,
        session=session,
        case=create_case(),
    )

    assert result["case_id"] == "CASE-TEST"

    assert result["transcript"] == (
        "Haan ji, main abhi payment "
        "kar deta hoon."
    )

    assert result["response_text"] == (
        "Bilkul ji, shukriya. "
        "Payment kar dijiye."
    )

    assert result["audio_path"] == (
        "output.mp3"
    )

    assert result["status"] == "completed"
    assert result["error"] is None

    assert result["intent"].intent == (
        CustomerIntent.CONFIRMS_PAYMENT
    )

    assert result["action"].value == (
        "record_payment_commitment"
    )

    assert result["turn_count"] == 2

def test_voice_pipeline_handles_stt_failure():

    pipeline = VoicePipeline(
        stt=FailingSTT(),
        tts=FakeTTS(),
        orchestrator=FakeOrchestrator(),
    )

    context = create_context()

    result = pipeline.process(
        "input.wav",
        "output.mp3",
        context,
    )

    assert result["status"] == "stt_failed"

    assert result["transcript"] is None

    assert result["response_text"] is None

    assert result["audio_path"] is None

    assert result["action"] is None


def test_voice_pipeline_handles_empty_transcript():

    class EmptySTT:

        def transcribe(self, audio_path):
            return ""

    pipeline = VoicePipeline(
        stt=EmptySTT(),
        tts=FakeTTS(),
        orchestrator=FakeOrchestrator(),
    )

    context = create_context()

    result = pipeline.process(
        "input.wav",
        "output.mp3",
        context,
    )

    assert result["status"] == "stt_empty"

    assert result["response_text"] is None

    assert result["action"] is None


def test_voice_pipeline_handles_orchestration_failure():

    pipeline = VoicePipeline(
        stt=FakeSTT(),
        tts=FakeTTS(),
        orchestrator=FailingOrchestrator(),
    )

    context = create_context()

    result = pipeline.process(
        "input.wav",
        "output.mp3",
        context,
    )

    assert result["status"] == (
        "orchestration_failed"
    )

    assert result["transcript"] == (
        "Haan ji, main abhi payment "
        "kar deta hoon."
    )

    assert result["response_text"] is None

    assert result["action"] is None


def test_voice_pipeline_handles_tts_failure():

    pipeline = VoicePipeline(
        stt=FakeSTT(),
        tts=FailingTTS(),
        orchestrator=FakeOrchestrator(),
    )

    context = create_context()

    result = pipeline.process(
        "input.wav",
        "output.mp3",
        context,
    )

    assert result["status"] == "tts_failed"

    assert result["transcript"] == (
        "Haan ji, main abhi payment "
        "kar deta hoon."
    )

    assert result["response_text"] == (
        "Bilkul ji, shukriya. "
        "Payment kar dijiye."
    )

    assert result["audio_path"] is None