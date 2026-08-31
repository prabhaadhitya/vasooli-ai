from pathlib import Path

from app.core.interfaces.stt import STTProvider
from app.core.interfaces.tts import TTSProvider
from app.models.case import Case
from app.models.conversation import ConversationSession
from app.models.voice_context import RecoveryContext
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)


class VoicePipeline:

    def __init__(
        self,
        stt: STTProvider,
        tts: TTSProvider,
        orchestrator: ConversationOrchestrator,
    ):
        self.stt = stt
        self.tts = tts
        self.orchestrator = orchestrator

    def process(
        self,
        input_audio: str | Path,
        output_audio: str | Path,
        context: RecoveryContext,
        session: ConversationSession | None = None,
        case: Case | None = None,
        customer_consented: bool = False,
    ) -> dict:

        # --------------------------------------------------
        # 1. Speech-to-text
        # --------------------------------------------------

        try:
            transcript = self.stt.transcribe(
                input_audio
            )

        except Exception as exc:
            return {
                "case_id": context.case_id,
                "transcript": None,
                "response_text": None,
                "audio_path": None,
                "intent": None,
                "state": (
                    session.state
                    if session is not None
                    else None
                ),
                "action": None,
                "execution_result": None,
                "turn_count": (
                    session.turn_count
                    if session is not None
                    else 0
                ),
                "status": "stt_failed",
                "error": (
                    "Customer speech could not be "
                    "transcribed."
                ),
            }

        # Do not continue if STT returned empty text.
        if not transcript or not transcript.strip():
            return {
                "case_id": context.case_id,
                "transcript": transcript,
                "response_text": None,
                "audio_path": None,
                "intent": None,
                "state": (
                    session.state
                    if session is not None
                    else None
                ),
                "action": None,
                "execution_result": None,
                "turn_count": (
                    session.turn_count
                    if session is not None
                    else 0
                ),
                "status": "stt_empty",
                "error": (
                    "No customer speech was detected."
                ),
            }

        # --------------------------------------------------
        # 2. Create conversation session
        # --------------------------------------------------

        if session is None:
            session = ConversationSession(
                session_id=(
                    f"VOICE-{context.case_id}"
                ),
                case_id=context.case_id,
            )

        # --------------------------------------------------
        # 3. Conversation orchestration
        # --------------------------------------------------

        try:
            conversation_result = (
                self.orchestrator.process_message(
                    session=session,
                    context=context,
                    customer_message=transcript,
                    case=case,
                    customer_consented=customer_consented,
                )
            )

        except Exception as exc:
            return {
                "case_id": context.case_id,
                "transcript": transcript,
                "response_text": None,
                "audio_path": None,
                "intent": None,
                "state": session.state,
                "action": None,
                "execution_result": None,
                "turn_count": session.turn_count,
                "status": "orchestration_failed",
                "error": (
                    "The conversation service is "
                    "temporarily unavailable."
                ),
                "debug_error": str(exc),
                "session": session,
            }

        response_text = (
            conversation_result["response_text"]
        )

        # --------------------------------------------------
        # 4. Text-to-speech
        # --------------------------------------------------

        try:
            output_path = self.tts.synthesize(
                response_text,
                output_audio,
            )

        except Exception:
            # The text response was successfully generated,
            # so preserve it even when audio generation fails.
            return {
                "case_id": context.case_id,
                "transcript": transcript,
                "response_text": response_text,
                "audio_path": None,
                "intent": conversation_result["intent"],
                "state": conversation_result["state"],
                "action": conversation_result["action"],
                "execution_result": (
                    conversation_result[
                        "execution_result"
                    ]
                ),
                "turn_count": (
                    conversation_result["turn_count"]
                ),
                "status": "tts_failed",
                "error": (
                    "Agent response was generated, "
                    "but audio could not be created."
                ),
                "session": session,
            }

        # --------------------------------------------------
        # 5. Successful result
        # --------------------------------------------------

        return {
            "case_id": context.case_id,
            "transcript": transcript,
            "response_text": response_text,
            "audio_path": str(output_path),
            "intent": conversation_result["intent"],
            "state": conversation_result["state"],
            "action": conversation_result["action"],
            "execution_result": (
                conversation_result[
                    "execution_result"
                ]
            ),
            "turn_count": (
                conversation_result["turn_count"]
            ),
            "status": "completed",
            "error": None,
            "session": session,
        }