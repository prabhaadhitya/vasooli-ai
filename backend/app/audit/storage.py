import sqlite3
from pathlib import Path

from app.models.recovery_event import RecoveryEvent


class AuditStorage:

    def __init__(
        self,
        db_path: str | Path = "audit.db",
    ):
        self.db_path = Path(db_path)

        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    def _connect(self):
        return sqlite3.connect(
            self.db_path
        )

    def _initialize_database(self):

        with self._connect() as connection:

            # ------------------------------------------
            # Existing audit table
            # ------------------------------------------

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,

                    transcript_reference TEXT,
                    customer_intent TEXT,
                    intent_confidence REAL,
                    agent_response TEXT,

                    diagnosis_result TEXT,
                    diagnosis_reasoning TEXT,

                    routing_decision TEXT,
                    routing_rule_triggered TEXT,

                    action_taken TEXT,
                    action_outcome TEXT,

                    detected_at TEXT,
                    actioned_at TEXT,
                    resolved_at TEXT
                )
                """
            )

            # Existing databases created before the
            # conversation-audit upgrade need these columns.
            self._add_column_if_missing(
                connection,
                "transcript_reference",
                "TEXT",
            )

            self._add_column_if_missing(
                connection,
                "customer_intent",
                "TEXT",
            )

            self._add_column_if_missing(
                connection,
                "intent_confidence",
                "REAL",
            )

            self._add_column_if_missing(
                connection,
                "agent_response",
                "TEXT",
            )

            # ------------------------------------------
            # Recovery lifecycle events
            # ------------------------------------------

            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS recovery_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    from_state TEXT NOT NULL,
                    to_state TEXT NOT NULL,
                    event TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            connection.commit()

    def _add_column_if_missing(
        self,
        connection,
        column_name: str,
        column_type: str,
    ) -> None:

        columns = connection.execute(
            "PRAGMA table_info(audit_logs)"
        ).fetchall()

        existing_columns = {
            column[1]
            for column in columns
        }

        if column_name not in existing_columns:

            connection.execute(
                f"""
                ALTER TABLE audit_logs
                ADD COLUMN {column_name}
                {column_type}
                """
            )

    # --------------------------------------------------
    # Existing audit-log persistence
    # --------------------------------------------------

    def save(
        self,
        entry: dict,
    ) -> None:

        with self._connect() as connection:

            connection.execute(
                """
                INSERT INTO audit_logs (
                    case_id,

                    transcript_reference,
                    customer_intent,
                    intent_confidence,
                    agent_response,

                    diagnosis_result,
                    diagnosis_reasoning,

                    routing_decision,
                    routing_rule_triggered,

                    action_taken,
                    action_outcome,

                    detected_at,
                    actioned_at,
                    resolved_at
                )
                VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?,
                    ?, ?,
                    ?, ?,
                    ?, ?, ?
                )
                """,
                (
                    entry.get("case_id"),

                    entry.get(
                        "transcript_reference"
                    ),
                    entry.get(
                        "customer_intent"
                    ),
                    entry.get(
                        "intent_confidence"
                    ),
                    entry.get(
                        "agent_response"
                    ),

                    entry.get(
                        "diagnosis_result"
                    ),
                    entry.get(
                        "diagnosis_reasoning"
                    ),

                    entry.get(
                        "routing_decision"
                    ),
                    entry.get(
                        "routing_rule_triggered"
                    ),

                    entry.get(
                        "action_taken"
                    ),
                    entry.get(
                        "action_outcome"
                    ),

                    entry.get("detected_at"),
                    entry.get("actioned_at"),
                    entry.get("resolved_at"),
                ),
            )

            connection.commit()

    # --------------------------------------------------
    # Recovery-event persistence
    # --------------------------------------------------

    def save_recovery_event(
        self,
        event: RecoveryEvent,
    ) -> None:

        with self._connect() as connection:

            connection.execute(
                """
                INSERT INTO recovery_events (
                    case_id,
                    from_state,
                    to_state,
                    event,
                    reason,
                    created_at
                )
                VALUES (
                    ?, ?, ?, ?, ?, ?
                )
                """,
                (
                    event.case_id,
                    event.from_state.value,
                    event.to_state.value,
                    event.event,
                    event.reason,
                    event.created_at.isoformat(),
                ),
            )

            connection.commit()

    # --------------------------------------------------
    # Existing case-audit retrieval
    # --------------------------------------------------

    def get_case_logs(
        self,
        case_id: str,
    ) -> list[dict]:

        with self._connect() as connection:

            connection.row_factory = (
                sqlite3.Row
            )

            rows = connection.execute(
                """
                SELECT
                    id,
                    case_id,

                    transcript_reference,
                    customer_intent,
                    intent_confidence,
                    agent_response,

                    diagnosis_result,
                    diagnosis_reasoning,

                    routing_decision,
                    routing_rule_triggered,

                    action_taken,
                    action_outcome,

                    detected_at,
                    actioned_at,
                    resolved_at

                FROM audit_logs

                WHERE case_id = ?

                ORDER BY id ASC
                """,
                (case_id,),
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]

    # --------------------------------------------------
    # Recovery-event retrieval
    # --------------------------------------------------

    def get_recovery_events(
        self,
        case_id: str,
    ) -> list[dict]:

        with self._connect() as connection:

            connection.row_factory = (
                sqlite3.Row
            )

            rows = connection.execute(
                """
                SELECT
                    id,
                    case_id,
                    from_state,
                    to_state,
                    event,
                    reason,
                    created_at

                FROM recovery_events

                WHERE case_id = ?

                ORDER BY id ASC
                """,
                (case_id,),
            ).fetchall()

            return [
                dict(row)
                for row in rows
            ]