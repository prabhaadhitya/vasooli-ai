# pyrefly: ignore [missing-import]
import pytest
import sqlite3
from pathlib import Path
from app.audit.storage import AuditStorage
from app.audit.logger import AuditLogger
from app.audit.verifier import AuditVerifier

@pytest.fixture
def audit_logger(tmp_path):
    db_path = tmp_path / "test_logger.db"
    storage = AuditStorage(db_path)
    return AuditLogger(storage)

def get_row(db_path, row_id):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (row_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def test_logger_existing_api_compatibility(audit_logger):
    # A. Call every existing logger method without causation_id
    id1 = audit_logger.log_diagnosis("c1", "res", "reason")
    assert isinstance(id1, int)
    row1 = get_row(audit_logger.storage.db_path, id1)
    assert row1 is not None
    assert row1["case_id"] == "c1"

    id2 = audit_logger.log_conversation("c1", "msg", "intent", 0.9, "act", "out", "resp")
    assert isinstance(id2, int)
    row2 = get_row(audit_logger.storage.db_path, id2)
    assert row2 is not None

    id3 = audit_logger.log_routing("c1", "dec", "rule")
    assert isinstance(id3, int)
    row3 = get_row(audit_logger.storage.db_path, id3)
    assert row3 is not None

    id4 = audit_logger.log_action("c1", "act", "out")
    assert isinstance(id4, int)
    row4 = get_row(audit_logger.storage.db_path, id4)
    assert row4 is not None

    id5 = audit_logger.log_transcript("c1", "ref")
    assert isinstance(id5, int)
    row5 = get_row(audit_logger.storage.db_path, id5)
    assert row5 is not None

    # D. Returned IDs are sequential
    assert id1 < id2 < id3 < id4 < id5
    assert len({id1, id2, id3, id4, id5}) == 5

def test_logger_causation_propagation_and_default(audit_logger):
    # C. Default behavior (omitted causation_id)
    id1 = audit_logger.log_diagnosis("c2", "res", "reason")
    row1 = get_row(audit_logger.storage.db_path, id1)
    assert row1["causation_id"] is None

    # B. Causation propagation (supplied causation_id)
    id2 = audit_logger.log_routing("c2", "dec", "rule", causation_id=id1)
    row2 = get_row(audit_logger.storage.db_path, id2)
    assert row2["causation_id"] == id1

def test_logger_hash_integrity_with_causation(audit_logger):
    # E. Hash integrity includes causation_id
    id1 = audit_logger.log_diagnosis("c3", "res", "reason")
    id2 = audit_logger.log_routing("c3", "dec", "rule", causation_id=id1)
    
    verifier = AuditVerifier(audit_logger.storage)
    assert verifier.verify().is_valid is True
    
    # Modify causation_id directly in DB to simulate tampering
    conn = sqlite3.connect(audit_logger.storage.db_path)
    conn.execute("UPDATE audit_logs SET causation_id = 9999 WHERE id = ?", (id2,))
    conn.commit()
    conn.close()
    
    # Verifier must catch the tamper
    res = verifier.verify()
    assert res.is_valid is False
    assert res.failure_type == "hash_mismatch"
    assert res.first_invalid_event_id == id2
