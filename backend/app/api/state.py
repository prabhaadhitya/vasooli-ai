from typing import Any

from app.models.conversation import ConversationSession


class BatchResultStore:

    def __init__(self):
        self._result: dict[str, Any] | None = None

    def set_result(
        self,
        result: dict[str, Any],
    ) -> None:
        self._result = result

    def get_result(
        self,
    ) -> dict[str, Any] | None:
        return self._result


class VoiceSessionStore:

    def __init__(self):
        self._sessions: dict[
            str,
            ConversationSession,
        ] = {}

    def get_session(
        self,
        case_id: str,
    ) -> ConversationSession | None:

        return self._sessions.get(case_id)

    def set_session(
        self,
        case_id: str,
        session: ConversationSession,
    ) -> None:

        self._sessions[case_id] = session

    def clear(self) -> None:

        self._sessions.clear()


batch_result_store = BatchResultStore()

voice_session_store = VoiceSessionStore()