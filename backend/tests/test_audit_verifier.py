# pyrefly: ignore [missing-import]
import pytest
import sqlite3
from datetime import datetime
from app.audit.storage import AuditStorage, GENESIS
from app.models.audit import AuditLogEntry
from app.audit.verifier import AuditVerifier

@pytest.fixture
def valid_chain_storage(tmp_path):
    db_path = tmp_path / "test_verifier.db"
    storage = AuditStorage(db_path)
    
    # Create 10 events
    for i in range(10):
        entry = AuditLogEntry(
            case_id=f"case_{i}",
            action_taken="initial_action",
            detected_at=datetime(2025, 1, 1),
            causation_id=i if i > 0 else None
        ).model_dump(mode="json")
        storage.save(entry)
        
    return storage

def test_verifier_valid_chain(valid_chain_storage):
    verifier = AuditVerifier(valid_chain_storage)
    
    # Prove read-only: state before
    conn = sqlite3.connect(valid_chain_storage.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), SUM(LENGTH(hash)) FROM audit_logs")
    count_before, hash_len_before = cursor.fetchone()
    conn.close()
    
    res = verifier.verify()
    assert res.is_valid is True
    assert res.verified_event_count == 10
    
    # Prove read-only: state after
    conn = sqlite3.connect(valid_chain_storage.db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*), SUM(LENGTH(hash)) FROM audit_logs")
    count_after, hash_len_after = cursor.fetchone()
    conn.close()
    
    assert count_before == count_after
    assert hash_len_before == hash_len_after

def test_verifier_modify_payload(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET action_taken = 'hacked' WHERE id = 5")
    conn.commit()
    conn.close()
    
    verifier = AuditVerifier(valid_chain_storage)
    res = verifier.verify()
    assert res.is_valid is False
    assert res.first_invalid_event_id == 5
    assert res.failure_type == "hash_mismatch"

def test_verifier_modify_timestamp(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET detected_at = '2099-01-01T00:00:00' WHERE id = 4")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    assert res.failure_type == "hash_mismatch"

def test_verifier_modify_case_id(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET case_id = 'hacked_case' WHERE id = 3")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    assert res.failure_type == "hash_mismatch"

def test_verifier_modify_causation_id(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET causation_id = 999 WHERE id = 6")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    assert res.failure_type == "hash_mismatch"

def test_verifier_modify_previous_hash(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET previous_hash = 'badhash' WHERE id = 5")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    # row 5's previous_hash won't match row 4's hash => broken_link or invalid_previous_hash
    assert res.failure_type in ("broken_link", "invalid_previous_hash")
    assert res.first_invalid_event_id == 5

def test_verifier_modify_stored_hash(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET hash = 'badhash' WHERE id = 5")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    # row 5's stored hash won't match recalculated hash
    assert res.failure_type == "hash_mismatch"

def test_verifier_delete_interior_row(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("DELETE FROM audit_logs WHERE id = 5")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    # row 6's previous hash will not match row 4's hash
    assert res.failure_type in ("broken_link", "invalid_previous_hash")
    assert res.first_invalid_event_id == 6

def test_verifier_reorder_events(valid_chain_storage):
    # Swap IDs of row 5 and 6
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET id = 999 WHERE id = 5")
    conn.execute("UPDATE audit_logs SET id = 5 WHERE id = 6")
    conn.execute("UPDATE audit_logs SET id = 6 WHERE id = 999")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    assert res.failure_type in ("invalid_previous_hash", "broken_link")

def test_verifier_tail_deletion(valid_chain_storage):
    # EXPECTED: tail truncation is undetected by design.
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("DELETE FROM audit_logs WHERE id = 10")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is True
    assert res.verified_event_count == 9

def test_verifier_genesis_tampering(valid_chain_storage):
    conn = sqlite3.connect(valid_chain_storage.db_path)
    conn.execute("UPDATE audit_logs SET previous_hash = 'hacked' WHERE id = 1")
    conn.commit()
    conn.close()
    
    res = AuditVerifier(valid_chain_storage).verify()
    assert res.is_valid is False
    assert res.failure_type == "missing_genesis"
    assert res.first_invalid_event_id == 1

def test_legacy_baseline_verification(tmp_path):
    db_path = tmp_path / "test_legacy_verify.db"
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            transcript_reference TEXT
        )
    """)
    conn.execute("INSERT INTO audit_logs (case_id, transcript_reference) VALUES ('c1', 'a')")
    conn.execute("INSERT INTO audit_logs (case_id, transcript_reference) VALUES ('c2', 'b')")
    conn.commit()
    conn.close()
    
    storage = AuditStorage(db_path) # backfills
    verifier = AuditVerifier(storage)
    res = verifier.verify()
    assert res.is_valid is True
    assert res.verified_event_count == 2
