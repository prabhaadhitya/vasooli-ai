from fastapi import APIRouter, HTTPException

from app.api.state import batch_result_store
from app.pipeline import VasooliPipeline

from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage
from pathlib import Path


router = APIRouter(
    prefix="/api",
    tags=["api"],
)


@router.get("/health")
def health():
    return {
        "status": "ok",
    }


@router.post("/run")
def run_pipeline():
    pipeline = VasooliPipeline()

    result = pipeline.run()

    batch_result_store.set_result(
        result
    )

    return {
        "total": result["total"],
        "successful": result["successful"],
        "failed": result["failed"],
    }


def _get_batch_result():
    result = batch_result_store.get_result()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No batch run is available.",
        )

    return result

def _get_audit_logger():
    database_path = (
        Path(__file__).parent.parent.parent
        / "vasooli_audit.db"
    )

    storage = AuditStorage(database_path)

    return AuditLogger(storage)

@router.get("/metrics")
def metrics():

    result = _get_batch_result()

    return result["report"].model_dump()


@router.get("/cases")
def cases():

    result = _get_batch_result()

    return [
        case.model_dump(mode="json")
        for case in result["cases"]
    ]


@router.get("/cases/{case_id}")
def case_detail(
    case_id: str,
):

    result = _get_batch_result()

    for case in result["cases"]:

        if case.case_id == case_id:
            return case.model_dump(
                mode="json"
            )

    raise HTTPException(
        status_code=404,
        detail="Case not found.",
    )

@router.get("/cases/{case_id}/conversation")
def case_conversation(
    case_id: str,
):

    _get_batch_result()

    audit_logger = _get_audit_logger()

    logs = audit_logger.get_case_logs(
        case_id
    )

    conversation = []

    for log in logs:

        if (
            log.get("transcript_reference")
            is not None
        ):
            conversation.append(
                {
                    "role": "customer",
                    "content": (
                        log[
                            "transcript_reference"
                        ]
                    ),
                }
            )

        if (
            log.get("agent_response")
            is not None
        ):
            conversation.append(
                {
                    "role": "agent",
                    "content": (
                        log["agent_response"]
                    ),
                }
            )

    return conversation


@router.get("/cases/{case_id}/audit")
def case_audit(
    case_id: str,
):

    _get_batch_result()

    audit_logger = _get_audit_logger()

    return audit_logger.get_case_logs(
        case_id
    )


@router.get("/cases/{case_id}/timeline")
def case_timeline(
    case_id: str,
):

    _get_batch_result()

    audit_logger = _get_audit_logger()

    return audit_logger.get_recovery_events(
        case_id
    )