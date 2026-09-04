import sqlite3
import hashlib
import json
from pathlib import Path
from datetime import datetime, timedelta

from app.models.recovery_event import RecoveryEvent

GENESIS = "GENESIS"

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

                    causation_id INTEGER,
                    previous_hash TEXT,
                    hash TEXT,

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


            self._add_column_if_missing(connection, "causation_id", "INTEGER")
            added_hash = self._add_column_if_missing(connection, "previous_hash", "TEXT")
            self._add_column_if_missing(connection, "hash", "TEXT")
            
            if added_hash:
                self._backfill_legacy_hashes(connection)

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
            return True
        return False

    def canonical_hash(self, entry: dict) -> str:
        keys_to_hash = [
            "previous_hash",
            "case_id",
            "causation_id",
            "transcript_reference",
            "customer_intent",
            "intent_confidence",
            "agent_response",
            "diagnosis_result",
            "diagnosis_reasoning",
            "routing_decision",
            "routing_rule_triggered",
            "action_taken",
            "action_outcome",
            "detected_at",
            "actioned_at",
            "resolved_at"
        ]
        payload = {}
        for key in keys_to_hash:
            val = entry.get(key)
            if val is not None:
                payload[key] = val
        
        canonical_json_bytes = json.dumps(
            payload,
            sort_keys=True,
            separators=(',', ':')
        ).encode('utf-8')
        
        return hashlib.sha256(canonical_json_bytes).hexdigest()

    def _backfill_legacy_hashes(self, connection):
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC")
        rows = cursor.fetchall()
        
        # Get column names
        cols = [description[0] for description in cursor.description]
        
        prev = GENESIS
        for row in rows:
            row_dict = dict(zip(cols, row))
            row_id = row_dict["id"]
            row_dict["previous_hash"] = prev
            row_hash = self.canonical_hash(row_dict)
            connection.execute(
                "UPDATE audit_logs SET previous_hash = ?, hash = ? WHERE id = ?",
                (prev, row_hash, row_id)
            )
            prev = row_hash

    # --------------------------------------------------
    # Existing audit-log persistence
    # --------------------------------------------------

    def save(
        self,
        entry: dict,
    ) -> int:

        connection = self._connect()
        connection.isolation_level = None  # Disable auto-commit for explicit transaction
        try:
            connection.execute("BEGIN EXCLUSIVE")
            cursor = connection.cursor()
            
            # 1. Obtain current chain tail
            cursor.execute("SELECT hash FROM audit_logs ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            previous_hash = row[0] if row else GENESIS
            
            # 2. Construct canonical envelope and hash
            entry_copy = entry.copy()
            entry_copy["previous_hash"] = previous_hash
            envelope_hash = self.canonical_hash(entry_copy)
            
            # 3. Insert row
            cursor.execute(
                """
                INSERT INTO audit_logs (
                    case_id,
                    causation_id,
                    previous_hash,
                    hash,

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
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?,
                    ?, ?,
                    ?, ?,
                    ?, ?, ?
                )
                """,
                (
                    entry_copy.get("case_id"),
                    entry_copy.get("causation_id"),
                    previous_hash,
                    envelope_hash,

                    entry_copy.get("transcript_reference"),
                    entry_copy.get("customer_intent"),
                    entry_copy.get("intent_confidence"),
                    entry_copy.get("agent_response"),

                    entry_copy.get("diagnosis_result"),
                    entry_copy.get("diagnosis_reasoning"),

                    entry_copy.get("routing_decision"),
                    entry_copy.get("routing_rule_triggered"),

                    entry_copy.get("action_taken"),
                    entry_copy.get("action_outcome"),

                    entry_copy.get("detected_at"),
                    entry_copy.get("actioned_at"),
                    entry_copy.get("resolved_at"),
                ),
            )

            connection.commit()
            return cursor.lastrowid
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get_recent_diagnosis_count(
        self,
        failure_type: str,
        window_minutes: int,
    ) -> int:
        cutoff = (datetime.now() - timedelta(minutes=window_minutes)).isoformat()
        with self._connect() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """
                SELECT COUNT(DISTINCT case_id) FROM audit_logs
                WHERE diagnosis_result = ?
                AND detected_at >= ?
                """,
                (failure_type, cutoff)
            )
            row = cursor.fetchone()
            return row[0] if row else 0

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
    # Causal path retrieval
    # --------------------------------------------------

    def get_causal_path(
        self,
        case_id: str,
    ) -> list[dict]:

        with self._connect() as connection:

            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT
                    *
                FROM audit_logs
                WHERE case_id = ?
                ORDER BY id ASC
                """,
                (case_id,),
            ).fetchall()

            events = [dict(row) for row in rows]
            if not events:
                return []
            
            event_map = {e["id"]: e for e in events}
            
            terminal = next((e for e in reversed(events) if e.get("action_taken") == "verified_settlement"), None)
            if not terminal:
                terminal = events[-1]
            
            path = []
            visited = set()
            
            current_id = terminal["id"]
            
            while current_id is not None:
                if current_id in visited:
                    raise ValueError(f"Causal chain integrity error: cycle detected at audit ID {current_id}")
                
                if current_id not in event_map:
                    raise ValueError(f"Incomplete chain: causation_id {current_id} not found in case {case_id}")
                    
                visited.add(current_id)
                current_event = event_map[current_id]
                path.append(current_event)
                
                current_id = current_event.get("causation_id")
            
            return list(reversed(path))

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

    # --------------------------------------------------
    # Bulk recovery-event retrieval
    # --------------------------------------------------

    def get_recovery_events_bulk(
        self,
        case_ids: list[str],
    ) -> dict[str, list[dict]]:

        if not case_ids:
            return {}

        with self._connect() as connection:
            connection.row_factory = sqlite3.Row

            placeholders = ",".join("?" * len(case_ids))

            rows = connection.execute(
                f"""
                SELECT
                    id,
                    case_id,
                    from_state,
                    to_state,
                    event,
                    reason,
                    created_at
                FROM recovery_events
                WHERE case_id IN ({placeholders})
                ORDER BY id ASC
                """,
                tuple(case_ids),
            ).fetchall()

            result = {case_id: [] for case_id in case_ids}
            for row in rows:
                result[row["case_id"]].append(dict(row))

            return result