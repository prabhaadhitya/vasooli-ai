from dataclasses import dataclass
from typing import Optional
import sqlite3

from app.audit.storage import AuditStorage, GENESIS

@dataclass
class VerificationResult:
    is_valid: bool
    verified_event_count: int
    first_invalid_event_id: Optional[int] = None
    failure_type: Optional[str] = None
    message: Optional[str] = None

class AuditVerifier:
    def __init__(self, storage: AuditStorage):
        self.storage = storage
    
    def verify(self) -> VerificationResult:
        conn = sqlite3.connect(self.storage.db_path)
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC")
            
            rows = cursor.fetchall()
            
            if not rows:
                return VerificationResult(is_valid=True, verified_event_count=0)
            
            # Get column names
            cols = [description[0] for description in cursor.description]
            
            expected_prev_hash = GENESIS
            count = 0
            
            for row in rows:
                row_dict = dict(zip(cols, row))
                row_id = row_dict["id"]
                stored_prev_hash = row_dict.get("previous_hash")
                stored_hash = row_dict.get("hash")
                
                # Check link to previous
                if stored_prev_hash != expected_prev_hash:
                    if count == 0 and stored_prev_hash != GENESIS:
                        return VerificationResult(
                            is_valid=False,
                            verified_event_count=count,
                            first_invalid_event_id=row_id,
                            failure_type="missing_genesis",
                            message="First event previous_hash is not GENESIS"
                        )
                    else:
                        return VerificationResult(
                            is_valid=False,
                            verified_event_count=count,
                            first_invalid_event_id=row_id,
                            failure_type="broken_link" if stored_prev_hash is None else "invalid_previous_hash",
                            message=f"Expected previous_hash {expected_prev_hash} but found {stored_prev_hash}"
                        )
                
                # Recalculate hash
                calculated_hash = self.storage.canonical_hash(row_dict)
                
                if calculated_hash != stored_hash:
                    return VerificationResult(
                        is_valid=False,
                        verified_event_count=count,
                        first_invalid_event_id=row_id,
                        failure_type="hash_mismatch",
                        message=f"Hash mismatch at event {row_id}"
                    )
                
                # Prepare for next event
                expected_prev_hash = stored_hash
                count += 1
                
            return VerificationResult(is_valid=True, verified_event_count=count)
            
        finally:
            conn.close()
