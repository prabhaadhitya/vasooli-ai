from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage


def test_audit_storage_creates_database(tmp_path):
    db_path = tmp_path / "test_audit.db"

    storage = AuditStorage(db_path)

    assert db_path.exists()


def test_audit_logger_saves_diagnosis(tmp_path):
    db_path = tmp_path / "test_audit.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_diagnosis(
        case_id="CASE-0001",
        diagnosis_result="soft_decline",
        diagnosis_reasoning=(
            "Temporary bank failure detected."
        ),
    )

    logs = logger.get_case_logs(
        "CASE-0001"
    )

    assert len(logs) == 1
    assert logs[0]["case_id"] == (
        "CASE-0001"
    )
    assert logs[0]["diagnosis_result"] == (
        "soft_decline"
    )


def test_audit_log_contains_reasoning(tmp_path):
    db_path = tmp_path / "test_audit.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_diagnosis(
        case_id="CASE-0002",
        diagnosis_result="hard_decline",
        diagnosis_reasoning=(
            "Payment was rejected decisively."
        ),
    )

    logs = logger.get_case_logs(
        "CASE-0002"
    )

    assert logs[0]["diagnosis_reasoning"] == (
        "Payment was rejected decisively."
    )


def test_audit_logger_saves_conversation(
    tmp_path,
):
    db_path = tmp_path / "test_audit.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_conversation(
        case_id="CASE-VOICE-001",
        customer_message=(
            "Haan ji, main abhi payment "
            "kar deta hoon."
        ),
        customer_intent=(
            "confirms_payment"
        ),
        intent_confidence=0.99,
        action_taken=(
            "record_payment_commitment"
        ),
        action_outcome=None,
        agent_response=(
            "Shukriya ji, payment ka "
            "intezaar rahega."
        ),
    )

    logs = logger.get_case_logs(
        "CASE-VOICE-001"
    )

    assert len(logs) == 1

    assert logs[0]["customer_intent"] == (
        "confirms_payment"
    )

    assert logs[0]["intent_confidence"] == (
        0.99
    )

    assert logs[0]["action_taken"] == (
        "record_payment_commitment"
    )

    assert logs[0]["agent_response"] == (
        "Shukriya ji, payment ka "
        "intezaar rahega."
    )


def test_audit_logger_saves_payment_outcome(
    tmp_path,
):
    db_path = tmp_path / "test_audit.db"

    storage = AuditStorage(db_path)
    logger = AuditLogger(storage)

    logger.log_conversation(
        case_id="CASE-PAYMENT-001",
        customer_message=(
            "Maine payment kar diya hai."
        ),
        customer_intent=(
            "payment_already_made"
        ),
        intent_confidence=1.0,
        action_taken=(
            "check_payment_status"
        ),
        action_outcome="pending",
        agent_response=(
            "Payment abhi receive nahi hua hai."
        ),
    )

    logs = logger.get_case_logs(
        "CASE-PAYMENT-001"
    )

    assert logs[0]["action_taken"] == (
        "check_payment_status"
    )

    assert logs[0]["action_outcome"] == (
        "pending"
    )