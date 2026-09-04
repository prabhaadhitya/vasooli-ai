# pyrefly: ignore [missing-import]
import pytest
import sqlite3
from pathlib import Path
from datetime import datetime

from app.audit.storage import AuditStorage, GENESIS
from app.models.audit import AuditLogEntry

def test_audit_chain_foundation(tmp_path):
    db_path = tmp_path / "test_audit.db"
    storage = AuditStorage(db_path)
    
    # 1. First event receives previous_hash == GENESIS
    entry1 = AuditLogEntry(
        case_id="case_1",
        transcript_reference="Hello",
        detected_at=datetime.now()
    ).model_dump(mode="json")
    
    storage.save(entry1)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT previous_hash, hash FROM audit_logs ORDER BY id ASC")
    rows = cursor.fetchall()
    assert len(rows) == 1
    assert rows[0][0] == GENESIS
    hash1 = rows[0][1]
    assert hash1 is not None

    # 2. Second event receives first event's hash as previous_hash
    entry2 = AuditLogEntry(
        case_id="case_2",
        transcript_reference="World",
        detected_at=datetime.now()
    ).model_dump(mode="json")
    
    storage.save(entry2)
    
    cursor.execute("SELECT previous_hash, hash FROM audit_logs ORDER BY id ASC")
    rows = cursor.fetchall()
    assert len(rows) == 2
    assert rows[1][0] == hash1
    hash2 = rows[1][1]
    
    # 3. Hash is deterministic (re-computing with same data gives same hash)
    # We can use canonical_hash directly
    # Entry2 saved has previous_hash injected
    entry2_copy = entry2.copy()
    entry2_copy["previous_hash"] = hash1
    expected_hash2 = storage.canonical_hash(entry2_copy)
    assert expected_hash2 == hash2

    # 4 & 5. Changing hashed persisted field changes expected hash
    entry2_modified = entry2_copy.copy()
    entry2_modified["transcript_reference"] = "Modified"
    modified_hash = storage.canonical_hash(entry2_modified)
    assert modified_hash != hash2
    
    conn.close()

def test_legacy_database_backfill(tmp_path):
    db_path = tmp_path / "test_legacy.db"
    
    # Create legacy schema
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE audit_logs (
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
    """)
    conn.execute("INSERT INTO audit_logs (case_id, transcript_reference) VALUES ('case_A', 'msg A')")
    conn.execute("INSERT INTO audit_logs (case_id, transcript_reference) VALUES ('case_B', 'msg B')")
    conn.commit()
    conn.close()
    
    # Initialize storage to trigger backfill
    storage = AuditStorage(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, previous_hash, hash FROM audit_logs ORDER BY id ASC")
    rows = cursor.fetchall()
    
    # Legacy rows are sequentially backfilled
    assert len(rows) == 2
    
    id1, prev1, hash1 = rows[0]
    id2, prev2, hash2 = rows[1]
    
    assert prev1 == GENESIS
    assert hash1 is not None
    
    assert prev2 == hash1
    assert hash2 is not None
    
    conn.close()
