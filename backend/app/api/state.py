from typing import Any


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


batch_result_store = BatchResultStore()