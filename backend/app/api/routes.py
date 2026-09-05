import httpx

from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from app.config import settings

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
    Request,
)
from app.api.state import (
    batch_result_store,
    voice_session_store,
)
from fastapi.responses import Response
from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage
from app.core.interfaces.voice_llm import VoiceLLM
from app.models.case import Case, FailureType, RetryRecord
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from app.models.conversation import ConversationSession
from app.models.voice_context import RecoveryContext
from app.pipeline import VasooliPipeline
from app.services.voice_pipeline_factory import (
    create_voice_pipeline,
)
from app.providers.factory import (
    create_stt_provider,
)
from app.providers.intent_factory import (
    create_intent_classifier,
)
from app.providers.tts_factory import (
    create_tts_provider,
)
from app.providers.voice_factory import (
    create_voice_llm,
)
from app.reporting.batch_report import (
    generate_batch_report,
)
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.services.voice_pipeline import (
    VoicePipeline,
)


router = APIRouter(
    prefix="/api",
    tags=["api"],
)

def _build_voice_context(
    case: Case,
) -> RecoveryContext:

    failure_type = (
        case.failure_type.value
        if case.failure_type is not None
        else "unknown"
    )

    return RecoveryContext(
        case_id=case.case_id,
        customer_name=case.customer_reference,
        customer_phone=case.customer_phone,
        amount=case.amount,
        currency="INR",
        failure_type=failure_type,
        urgency_score=50,
        value_score=min(
            100,
            case.amount / 100,
        ),
        retry_count=case.retry_history.count,
    )

def _find_case_by_phone(
    phone_number: str,
) -> Case | None:
    """
    Find the first recovery case associated with
    the supplied customer phone number.

    The current development implementation uses the
    in-memory batch result store. In production this
    should be replaced by a database/customer lookup.
    """

    if not phone_number:
        return None

    result = _get_batch_result()

    if result is None:
        return None

    normalized_target = phone_number.replace("+91", "").replace("-", "").replace(" ", "").lstrip("0")[-10:]

    for case in result.get("cases", []):
        if not case.customer_phone:
            continue
        
        normalized_case = case.customer_phone.replace("+91", "").replace("-", "").replace(" ", "").lstrip("0")[-10:]
        
        if case.customer_phone == phone_number or (normalized_target and normalized_case == normalized_target):
            return case

    return None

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
        return None

    return result


def _get_case(
    case_id: str,
) -> Case:

    result = _get_batch_result()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No batch run is available.",
        )

    for case in result["cases"]:

        if case.case_id == case_id:
            return case

    raise HTTPException(
        status_code=404,
        detail="Case not found.",
    )


def _get_audit_logger():

    database_path = (
        Path(__file__).parent.parent.parent
        / "vasooli_audit.db"
    )

    storage = AuditStorage(
        database_path
    )

    return AuditLogger(storage)


def _build_recovery_context(
    case: Case,
) -> RecoveryContext:

    failure_type = (
        case.failure_type.value
        if case.failure_type is not None
        else "unknown"
    )

    audit_logger = _get_audit_logger()
    logs = audit_logger.get_case_logs(case.case_id)
    latest_audit_id = logs[-1]["id"] if logs else None

    return RecoveryContext(
        case_id=case.case_id,
        customer_name=case.customer_reference,
        customer_phone=case.customer_phone,
        amount=case.amount,
        currency="INR",
        failure_type=failure_type,
        urgency_score=50,
        value_score=min(
            100,
            case.amount / 100,
        ),
        retry_count=(
            case.retry_history.count
        ),
        audit_id=latest_audit_id,
    )


def _create_voice_pipeline() -> VoicePipeline:

    stt = create_stt_provider()

    tts = create_tts_provider()

    intent_classifier = (
        create_intent_classifier()
    )

    voice_llm: VoiceLLM = (
        create_voice_llm()
    )

    audit_logger = _get_audit_logger()

    action_executor = (
        VoiceActionExecutor()
    )

    orchestrator = (
        ConversationOrchestrator(
            intent_classifier=intent_classifier,
            llm=voice_llm,
            action_executor=action_executor,
            audit_logger=audit_logger,
        )
    )

    return VoicePipeline(
        stt=stt,
        tts=tts,
        orchestrator=orchestrator,
    )


@router.get("/metrics")
def metrics():

    result = _get_batch_result()

    if result is None:
        return generate_batch_report(
            cases=[],
            results=[],
            audit_logger=_get_audit_logger(),
        ).model_dump()

    # Rebuild the report from the current persisted recovery events.
    # Conversation-driven payments can change the recovery state after the
    # original batch report was created. Returning the cached report here
    # would leave the dashboard with stale financial metrics.
    report = generate_batch_report(
        cases=result.get("cases", []),
        results=result.get("results", []),
        audit_logger=_get_audit_logger(),
    )

    result["report"] = report
    batch_result_store.set_result(result)

    return report.model_dump()


class CreateCaseRequest(BaseModel):
    customer_reference: str
    amount: float = Field(gt=0)
    failure_type: str
    customer_phone: str | None = None


@router.post("/cases")
def create_case(payload: CreateCaseRequest):
    case_id = f"CASE-{uuid4().hex[:8].upper()}"

    try:
        failure_type_enum = FailureType(payload.failure_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid failure type.",
        )

    case = Case(
        case_id=case_id,
        source="api_manual",
        amount=payload.amount,
        customer_reference=payload.customer_reference,
        customer_phone=payload.customer_phone,
        failure_type=failure_type_enum,
        timestamp=datetime.now(timezone.utc),
        retry_history=RetryRecord(count=0, previous_actions=[])
    )

    try:
        pipeline = VasooliPipeline()
        planned_result = pipeline.recovery_orchestrator.process_case(case)
        
        result = pipeline.recovery_orchestrator.execute_recovery(
            case=case,
            recovery_result=planned_result,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline failure: {str(e)}",
        )

    current_state = _get_batch_result()
    if current_state is None:
        current_state = {
            "total": 0,
            "successful": 0,
            "failed": 0,
            "cases": [],
            "results": [],
            "report": None
        }

    current_state["cases"].append(case)
    current_state["results"].append(result)
    current_state["total"] += 1
    current_state["successful"] += 1

    current_state["report"] = generate_batch_report(
        cases=current_state["cases"],
        results=current_state["results"],
        audit_logger=_get_audit_logger(),
    )

    batch_result_store.set_result(current_state)

    execution_res = None
    if result.execution_result is not None:
        if hasattr(result.execution_result, "model_dump"):
            execution_res = result.execution_result.model_dump(mode="json")
        elif hasattr(result.execution_result, "__dict__"):
            execution_res = result.execution_result.__dict__

    return {
        "case": case.model_dump(mode="json"),
        "result": {
            "case_id": result.case_id,
            "lifecycle_state": result.lifecycle_state.value if hasattr(result.lifecycle_state, "value") else result.lifecycle_state,
            "routing_decision": {
                "action": result.routing_decision.action.value if hasattr(result.routing_decision.action, "value") else result.routing_decision.action,
                "rule_triggered": result.routing_decision.rule_triggered,
                "reason": result.routing_decision.reason
            },
            "execution_result": execution_res,
            "escalation_required": result.escalation_required,
            "reason": result.reason
        }
    }


@router.get("/cases")
def cases():

    result = _get_batch_result()

    if result is None:
        return []
        
    results_map = {
        r.case_id: r
        for r in result.get("results", [])
    }

    output = []
    for case in result.get("cases", []):
        case_dict = case.model_dump(mode="json")
        recovery_result = results_map.get(case.case_id)
        if recovery_result:
            raw_state = recovery_result.lifecycle_state.value if hasattr(recovery_result.lifecycle_state, "value") else recovery_result.lifecycle_state
            case_dict["lifecycle_state"] = str(raw_state).upper() if raw_state else "UNKNOWN"
            case_dict["reason"] = recovery_result.reason
        else:
            case_dict["lifecycle_state"] = "unknown"
            case_dict["reason"] = None
        output.append(case_dict)

    return output


@router.get("/cases/{case_id}")
def case_detail(
    case_id: str,
):

    case = _get_case(case_id)
    case_dict = case.model_dump(mode="json")
    
    result = _get_batch_result()
    if result:
        results_map = {r.case_id: r for r in result.get("results", [])}
        recovery_result = results_map.get(case_id)
        if recovery_result:
            raw_state = recovery_result.lifecycle_state.value if hasattr(recovery_result.lifecycle_state, "value") else recovery_result.lifecycle_state
            case_dict["lifecycle_state"] = str(raw_state).upper() if raw_state else "UNKNOWN"
            case_dict["reason"] = recovery_result.reason
            
    return case_dict


@router.get(
    "/cases/{case_id}/conversation"
)
def case_conversation(
    case_id: str,
):

    _get_case(case_id)

    audit_logger = _get_audit_logger()

    logs = audit_logger.get_case_logs(
        case_id
    )

    conversation = []

    for log in logs:

        if (
            log.get(
                "transcript_reference"
            )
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
            log.get(
                "agent_response"
            )
            is not None
        ):
            conversation.append(
                {
                    "role": "agent",
                    "content": (
                        log[
                            "agent_response"
                        ]
                    ),
                }
            )

    return conversation


@router.get(
    "/cases/{case_id}/causal-chain"
)
def case_causal_chain(
    case_id: str,
):
    from fastapi import HTTPException
    
    _get_case(case_id)
    audit_logger = _get_audit_logger()
    
    try:
        chain = audit_logger.get_causal_path(case_id)
        return {"causal_chain": chain, "status": "complete"}
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )


@router.post(
    "/cases/{case_id}/conversation"
)
def case_conversation_message(
    case_id: str,
    payload: dict,
):

    case = _get_case(case_id)

    message = payload.get(
        "message"
    )

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message is required.",
        )

    customer_consented = bool(
        payload.get(
            "customer_consented",
            False,
        )
    )

    context = _build_recovery_context(
        case
    )

    session = (
        voice_session_store.get_session(
            case_id
        )
    )

    if session is None:

        session = ConversationSession(
            session_id=(
                f"VOICE-{case_id}-{uuid4().hex[:8]}"
            ),
            case_id=case_id,
        )

    context.payment_link_id = session.payment_link_id

    audit_logger = _get_audit_logger()

    orchestrator = create_voice_pipeline(
        audit_logger
    ).orchestrator

    result = orchestrator.process_message(
        session=session,
        context=context,
        customer_message=message,
        case=case,
        customer_consented=customer_consented,
    )

    session.payment_link_id = context.payment_link_id

    voice_session_store.set_session(
        case_id,
        session,
    )

    return {
        "case_id": case_id,
        "response_text": result[
            "response_text"
        ],
        "intent": (
            result["intent"].model_dump()
            if hasattr(
                result["intent"],
                "model_dump",
            )
            else result["intent"]
        ),
        "action": (
            result["action"].value
            if hasattr(
                result["action"],
                "value",
            )
            else result["action"]
        ),
        "state": (
            result["state"].value
            if hasattr(
                result["state"],
                "value",
            )
            else result["state"]
        ),
        "recovery_lifecycle_state": (
            result[
                "recovery_lifecycle_state"
            ].value
            if hasattr(
                result[
                    "recovery_lifecycle_state"
                ],
                "value",
            )
            else result[
                "recovery_lifecycle_state"
            ]
        ),
        "turn_count": result[
            "turn_count"
        ],
        "customer_guardrail": (
            result["customer_guardrail"].model_dump()
            if hasattr(result["customer_guardrail"], "model_dump")
            else result["customer_guardrail"].__dict__
        ),
        "execution_result": (
            result[
                "execution_result"
            ].model_dump()
            if result[
                "execution_result"
            ] is not None
            and hasattr(
                result[
                    "execution_result"
                ],
                "model_dump",
            )
            else result[
                "execution_result"
            ]
        ),
    }

@router.post(
    "/cases/{case_id}/voice"
)
async def case_voice(
    case_id: str,
    audio: UploadFile = File(...),
):

    result = _get_batch_result()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No batch run is available.",
        )

    case = None

    for item in result["cases"]:

        if item.case_id == case_id:
            case = item
            break

    if case is None:
        raise HTTPException(
            status_code=404,
            detail="Case not found.",
        )

    context = _build_voice_context(
        case
    )

    session = (
        voice_session_store.get_session(
            case_id
        )
    )

    if session is None:

        session = ConversationSession(
            session_id=(
                f"VOICE-{case_id}-"
                f"{uuid4().hex[:8]}"
            ),
            case_id=case_id,
        )

    suffix = Path(
        audio.filename or ""
    ).suffix

    if not suffix:
        suffix = ".wav"

    input_path = None

    output_path = None

    try:

        with NamedTemporaryFile(
            delete=False,
            suffix=suffix,
        ) as input_file:

            input_path = Path(
                input_file.name
            )

            input_file.write(
                await audio.read()
            )

        output_path = (
            input_path.parent
            / (
                f"vasooli-response-"
                f"{uuid4().hex}.mp3"
            )
        )

        audit_logger = _get_audit_logger()

        pipeline = create_voice_pipeline(
            audit_logger
        )

        voice_result = pipeline.process(
            input_audio=input_path,
            output_audio=output_path,
            context=context,
            session=session,
            case=case,
        )

        voice_session_store.set_session(
            case_id,
            session,
        )

        return {
            "case_id": voice_result[
                "case_id"
            ],
            "status": voice_result[
                "status"
            ],
            "transcript": voice_result[
                "transcript"
            ],
            "response_text": voice_result[
                "response_text"
            ],
            "audio_path": voice_result[
                "audio_path"
            ],
            "intent": (
                voice_result["intent"].model_dump()
                if voice_result["intent"]
                is not None
                and hasattr(
                    voice_result["intent"],
                    "model_dump",
                )
                else None
            ),
            "state": (
                voice_result["state"].value
                if hasattr(
                    voice_result["state"],
                    "value",
                )
                else voice_result["state"]
            ),
            "action": (
                voice_result["action"].value
                if hasattr(
                    voice_result["action"],
                    "value",
                )
                else voice_result["action"]
            ),
            "execution_result": (
                voice_result[
                    "execution_result"
                ].__dict__
                if voice_result[
                    "execution_result"
                ] is not None
                and hasattr(
                    voice_result[
                        "execution_result"
                    ],
                    "__dict__",
                )
                else None
            ),
            "turn_count": voice_result[
                "turn_count"
            ],
            "error": voice_result[
                "error"
            ],
        }

    finally:

        if input_path is not None:

            try:
                input_path.unlink(
                    missing_ok=True
                )
            except Exception:
                pass

@router.get(
    "/cases/{case_id}/audit"
)
def case_audit(
    case_id: str,
):

    _get_case(case_id)

    audit_logger = _get_audit_logger()

    return audit_logger.get_case_logs(
        case_id
    )


@router.get(
    "/cases/{case_id}/timeline"
)
def case_timeline(
    case_id: str,
):

    _get_case(case_id)

    audit_logger = _get_audit_logger()

    return audit_logger.get_recovery_events(
        case_id
    )

# ============================================================
# Twilio Voice Webhooks
# ============================================================

from twilio.request_validator import RequestValidator  # type: ignore

async def validate_twilio_request(request: Request):
    if not settings.twilio_auth_token:
        raise HTTPException(
            status_code=403,
            detail="Missing Twilio auth token configuration.",
        )
    
    validator = RequestValidator(settings.twilio_auth_token)
    signature = request.headers.get("X-Twilio-Signature", "")
    
    if not signature:
        raise HTTPException(
            status_code=403,
            detail="Missing Twilio signature.",
        )
        
    url = str(request.url)
    # Twilio validation requires HTTPS if behind a proxy
    if request.headers.get("x-forwarded-proto") == "https":
        url = url.replace("http://", "https://", 1)
        
    form_data = await request.form()
    params = dict(form_data)
    
    if not validator.validate(url, params, signature):
        raise HTTPException(
            status_code=403,
            detail="Invalid Twilio signature.",
        )



@router.post("/twilio/voice")
async def twilio_voice(
    request: Request,
    From: str = Form(""),
    To: str = Form(""),
    CallSid: str = Form(""),
):
    """
    Initial Twilio voice webhook.

    Twilio sends the caller information as form data.

    The current development flow is:

        Customer calls
            ↓
        Twilio
            ↓
        /api/twilio/voice
            ↓
        <Record>
            ↓
        /api/twilio/recording
    """

    await validate_twilio_request(request)

    case = _find_case_by_phone(From)

    # --------------------------------------------------------
    # Unknown customer
    # --------------------------------------------------------

    if case is None:

        twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="hi-IN">
        Namaste. Aapke payment ke sambandh mein
        humne call kiya tha.
        Kripya hamare customer support se sampark karein.
    </Say>
    <Hangup/>
</Response>"""

        return Response(
            content=twiml,
            media_type="application/xml",
        )

    # --------------------------------------------------------
    # Get or create conversation session
    # --------------------------------------------------------

    session = voice_session_store.get_session(
        case.case_id
    )

    if session is None:

        session = ConversationSession(
            session_id=(
                f"TWILIO-{CallSid or uuid4().hex[:8]}"
            ),
            case_id=case.case_id,
        )

        voice_session_store.set_session(
            case.case_id,
            session,
        )

    # --------------------------------------------------------
    # Ask customer to speak
    # --------------------------------------------------------

    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="hi-IN">
        Namaste {case.customer_reference}.
        Aapke payment ke sambandh mein
        Vasooli AI se call hai.
        Kripya apna jawab dein.
    </Say>

    <Record
        maxLength="60"
        playBeep="true"
        action="/api/twilio/recording"
        method="POST"
    />
</Response>"""

    return Response(
        content=twiml,
        media_type="application/xml",
    )


@router.post("/twilio/recording")
async def twilio_recording(
    request: Request,
    From: str = Form(""),
    CallSid: str = Form(""),
    RecordingUrl: str = Form(""),
):
    """
    Twilio recording callback.

    Flow:

        Twilio RecordingUrl
            ↓
        Download recording
            ↓
        VoicePipeline
            ↓
        Sarvam STT
            ↓
        Gemini conversation
            ↓
        Recovery action
            ↓
        Sarvam TTS
    """

    await validate_twilio_request(request)

    # --------------------------------------------------------
    # 1. Validate required Twilio fields
    # --------------------------------------------------------

    if not CallSid:
        raise HTTPException(
            status_code=400,
            detail="CallSid is required.",
        )

    if not RecordingUrl:
        raise HTTPException(
            status_code=400,
            detail="RecordingUrl is required.",
        )

    # --------------------------------------------------------
    # 2. Find customer case
    # --------------------------------------------------------

    case = _find_case_by_phone(From)

    if case is None:
        twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="hi-IN">
        Maaf kijiye, aapka record nahi mila.
    </Say>
    <Hangup/>
</Response>"""
        return Response(content=twiml, media_type="application/xml")

    # --------------------------------------------------------
    # 3. Get/create conversation session
    # --------------------------------------------------------

    session = voice_session_store.get_session(
        case.case_id
    )

    if session is None:
        session = ConversationSession(
            session_id=(
                f"TWILIO-{CallSid}"
            ),
            case_id=case.case_id,
        )

    # --------------------------------------------------------
    # 4. Download Twilio recording
    # --------------------------------------------------------

    recording_path = None
    output_path = None

    try:

        # Twilio normally provides the recording without
        # an extension. Request the WAV representation.
        download_url = (
            f"{RecordingUrl}.wav"
        )

        async with httpx.AsyncClient(
            timeout=60.0
        ) as client:

            response = await client.get(
                download_url,
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=(
                    "Unable to download the "
                    "Twilio recording."
                ),
            )

        # ----------------------------------------------------
        # 5. Save recording temporarily
        # ----------------------------------------------------

        with NamedTemporaryFile(
            delete=False,
            suffix=".wav",
        ) as recording_file:

            recording_path = Path(
                recording_file.name
            )

            recording_file.write(
                response.content
            )

        # ----------------------------------------------------
        # 6. Generate response audio path
        # ----------------------------------------------------

        output_path = (
            Path("media/voice")
            / (
                f"vasooli-twilio-response-"
                f"{uuid4().hex}.mp3"
            )
        )

        # ----------------------------------------------------
        # 7. Create complete voice pipeline
        # ----------------------------------------------------

        audit_logger = _get_audit_logger()

        pipeline = create_voice_pipeline(
            audit_logger
        )

        context = _build_voice_context(
            case
        )

        # ----------------------------------------------------
        # 8. Process customer speech
        # ----------------------------------------------------

        voice_result = pipeline.process(
            input_audio=recording_path,
            output_audio=output_path,
            context=context,
            session=session,
            case=case,
        )

        # ----------------------------------------------------
        # 9. Persist conversation session
        # ----------------------------------------------------

        voice_session_store.set_session(
            case.case_id,
            session,
        )

        # ----------------------------------------------------
        # 10. Return processing result
        # ----------------------------------------------------

        audio_path = voice_result.get("audio_path")
        
        if not audio_path:
            twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say language="hi-IN">
        Maaf kijiye, abhi technical dikkat aa gayi hai.
        Kripya thodi der baad dobara sampark karein.
    </Say>
    <Hangup/>
</Response>"""
            return Response(content=twiml, media_type="application/xml")
            
        if not settings.voice_public_base_url:
            raise HTTPException(
                status_code=500,
                detail="VOICE_PUBLIC_BASE_URL is not configured.",
            )
            
        filename = Path(audio_path).name
        public_audio_url = f"{settings.voice_public_base_url.rstrip('/')}/media/voice/{filename}"
        
        twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Play>{public_audio_url}</Play>

    <Record
        maxLength="60"
        playBeep="true"
        action="/api/twilio/recording"
        method="POST"
    />
</Response>"""

        return Response(content=twiml, media_type="application/xml")

    except HTTPException:
        raise

    except Exception:
        twiml = """<?xml version="1.0" encoding="UTF-8"?>
            <Response>
                <Say language="hi-IN">
                    Maaf kijiye, hum is samay aapki awaaz process nahi kar paaye. 
                    Kripya dobara koshish karein.
                </Say>
                <Hangup/>
            </Response>"""
        return Response(content=twiml, media_type="application/xml")

    finally:

        # ----------------------------------------------------
        # 11. Delete downloaded customer recording
        # ----------------------------------------------------

        if recording_path is not None:

            try:
                recording_path.unlink(
                    missing_ok=True
                )
            except Exception:
                pass


class BacktestRequest(BaseModel):
    high_value_threshold: float = Field(..., ge=0)


class BacktestFinancialImpact(BaseModel):
    total_amount_at_risk: float
    total_amount_recovered: float
    total_amount_restrained: float
    total_amount_unresolved: float


class BacktestResponse(BaseModel):
    flipped_to_restrained: list[str]
    flipped_to_allowed: list[str]
    flipped_to_restrained_amount: float
    flipped_to_allowed_amount: float
    financial_impact: BacktestFinancialImpact
    reconciliation_valid: bool


@router.post("/guardrails/backtest", response_model=BacktestResponse)
def guardrail_backtest(
    request: BacktestRequest,
):
    result = _get_batch_result()
    if not result or not result.get("cases"):
        raise HTTPException(
            status_code=404,
            detail="No completed batch available for backtesting.",
        )

    cases = result["cases"]
    results_map = {r.case_id: r for r in result.get("results", [])}

    flipped_to_restrained = []
    flipped_to_allowed = []
    flipped_to_restrained_amount = 0.0
    flipped_to_allowed_amount = 0.0

    # Historical metrics baseline
    if "report" not in result:
        raise HTTPException(
            status_code=500,
            detail="Batch report missing from completed batch.",
        )
    batch_report = result["report"]
    hist_restrained = batch_report.total_amount_restrained
    hist_unresolved = batch_report.total_amount_unresolved
    hist_recovered = batch_report.total_amount_recovered
    hist_at_risk = batch_report.total_amount_at_risk

    for case in cases:
        recovery_result = results_map.get(case.case_id)
        if not recovery_result:
            continue

        # 1. Evaluate historical blocker
        raw_state = getattr(recovery_result.lifecycle_state, "value", recovery_result.lifecycle_state)
        
        is_escalated = str(raw_state).lower() == "escalated"
        historical_high_value_blocked = False
        
        if recovery_result.routing_decision:
            if recovery_result.routing_decision.rule_triggered == "high_value_human_review":
                historical_high_value_blocked = True

        # 2. Evaluate simulated blocker
        retry_bypassed = case.retry_history.count >= settings.max_retry_attempts
        simulated_high_value_blocked = False
        if not retry_bypassed and case.amount > request.high_value_threshold:
            simulated_high_value_blocked = True

        # 3. Flips
        if historical_high_value_blocked and not simulated_high_value_blocked:
            flipped_to_allowed.append(case.case_id)
            flipped_to_allowed_amount += float(case.amount)
        elif not historical_high_value_blocked and simulated_high_value_blocked:
            # We must only consider it flipped to restrained if it wasn't ALREADY blocked by something else!
            # The spec says:
            # "historical_high_value_blocked == false AND simulated_high_value_blocked == true"
            # But we must not classify unrelated historical escalations as high-value flips.
            # If it was historically blocked by circuit breaker, it's NOT a flip to restrained (it was already restrained).
            if not is_escalated:
                flipped_to_restrained.append(case.case_id)
                flipped_to_restrained_amount += float(case.amount)

    simulated_restrained = hist_restrained - flipped_to_allowed_amount + flipped_to_restrained_amount
    simulated_unresolved = hist_unresolved + flipped_to_allowed_amount - flipped_to_restrained_amount
    simulated_recovered = hist_recovered

    # Floating point arithmetic rounding
    simulated_restrained = round(simulated_restrained, 2)
    simulated_unresolved = round(simulated_unresolved, 2)
    
    reconciliation_valid = abs(hist_at_risk - (simulated_recovered + simulated_restrained + simulated_unresolved)) < 0.01

    return BacktestResponse(
        flipped_to_restrained=flipped_to_restrained,
        flipped_to_allowed=flipped_to_allowed,
        flipped_to_restrained_amount=flipped_to_restrained_amount,
        flipped_to_allowed_amount=flipped_to_allowed_amount,
        financial_impact=BacktestFinancialImpact(
            total_amount_at_risk=hist_at_risk,
            total_amount_recovered=simulated_recovered,
            total_amount_restrained=simulated_restrained,
            total_amount_unresolved=simulated_unresolved,
        ),
        reconciliation_valid=reconciliation_valid,
    )