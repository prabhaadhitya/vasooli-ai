from datetime import datetime

from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage
from app.models.recovery_event import RecoveryEvent
from app.orchestration.recovery_lifecycle import (
    RecoveryLifecycleState,
)


def test_recovery_event_model():

    event = RecoveryEvent(
        case_id="CASE-EVENT-001",
        from_state=RecoveryLifecycleState.NEW,
        to_state=RecoveryLifecycleState.DIAGNOSED,
        event="diagnosis_completed",
        reason="Payment failure diagnosed.",
    )

    assert event.case_id == "CASE-EVENT-001"

    assert (
        event.from_state
        == RecoveryLifecycleState.NEW
    )

    assert (
        event.to_state
        == RecoveryLifecycleState.DIAGNOSED
    )

    assert event.event == (
        "diagnosis_completed"
    )

    assert event.reason == (
        "Payment failure diagnosed."
    )

    assert isinstance(
        event.created_at,
        datetime,
    )


def test_storage_creates_recovery_events_table(
    tmp_path,
):

    db_path = tmp_path / "recovery_events.db"

    storage = AuditStorage(db_path)

    import sqlite3

    connection = sqlite3.connect(db_path)

    tables = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        """
    ).fetchall()

    connection.close()

    table_names = {
        table[0]
        for table in tables
    }

    assert "recovery_events" in table_names


def test_logger_saves_recovery_event(
    tmp_path,
):

    db_path = tmp_path / "recovery_events.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_recovery_event(
        case_id="CASE-EVENT-002",
        from_state=(
            RecoveryLifecycleState.NEW
        ),
        to_state=(
            RecoveryLifecycleState.DIAGNOSED
        ),
        event="diagnosis_completed",
        reason="Temporary failure diagnosed.",
    )

    events = logger.get_recovery_events(
        "CASE-EVENT-002"
    )

    assert len(events) == 1

    assert (
        events[0]["case_id"]
        == "CASE-EVENT-002"
    )

    assert (
        events[0]["from_state"]
        == "new"
    )

    assert (
        events[0]["to_state"]
        == "diagnosed"
    )

    assert (
        events[0]["event"]
        == "diagnosis_completed"
    )


def test_multiple_recovery_events_preserve_order(
    tmp_path,
):

    db_path = tmp_path / "recovery_events.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_recovery_event(
        case_id="CASE-EVENT-003",
        from_state=(
            RecoveryLifecycleState.NEW
        ),
        to_state=(
            RecoveryLifecycleState.DIAGNOSED
        ),
        event="diagnosis_completed",
        reason="Diagnosis completed.",
    )

    logger.log_recovery_event(
        case_id="CASE-EVENT-003",
        from_state=(
            RecoveryLifecycleState.DIAGNOSED
        ),
        to_state=(
            RecoveryLifecycleState.RECOVERY_PLANNED
        ),
        event="recovery_planned",
        reason="Recovery strategy selected.",
    )

    events = logger.get_recovery_events(
        "CASE-EVENT-003"
    )

    assert len(events) == 2

    assert (
        events[0]["to_state"]
        == "diagnosed"
    )

    assert (
        events[1]["to_state"]
        == "recovery_planned"
    )


def test_recovery_events_are_case_specific(
    tmp_path,
):

    db_path = tmp_path / "recovery_events.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_recovery_event(
        case_id="CASE-A",
        from_state=(
            RecoveryLifecycleState.NEW
        ),
        to_state=(
            RecoveryLifecycleState.DIAGNOSED
        ),
        event="diagnosis_completed",
        reason="Case A diagnosed.",
    )

    logger.log_recovery_event(
        case_id="CASE-B",
        from_state=(
            RecoveryLifecycleState.NEW
        ),
        to_state=(
            RecoveryLifecycleState.DIAGNOSED
        ),
        event="diagnosis_completed",
        reason="Case B diagnosed.",
    )

    events = logger.get_recovery_events(
        "CASE-A"
    )

    assert len(events) == 1

    assert (
        events[0]["case_id"]
        == "CASE-A"
    )