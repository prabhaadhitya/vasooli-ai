from datetime import datetime
from unittest.mock import patch

from fastapi.testclient import TestClient
from twilio.request_validator import RequestValidator  # type: ignore
import httpx

from app.api.state import batch_result_store
from app.main import app
from app.models.case import Case, FailureType
from unittest.mock import patch


client = TestClient(app)
TEST_AUTH_TOKEN = "dummy_auth_token_for_testing"

def client_post_twilio(url: str, data: dict, auth_token: str = TEST_AUTH_TOKEN, signature: str = None) -> httpx.Response:
    # URL needs to match what FastAPI receives, which is usually http://testserver...
    full_url = f"http://testserver{url}"
    
    if signature is None:
        validator = RequestValidator(auth_token)
        signature = validator.compute_signature(full_url, data)
        
    headers = {}
    if signature is not False:  # allows testing missing signature by passing False
        headers["X-Twilio-Signature"] = signature
        
    with patch("app.api.routes.settings.twilio_auth_token", auth_token):
        return client.post(url, data=data, headers=headers)



TEST_PHONE = "+916301864103"
TEST_TWILIO_NUMBER = "+13206846837"


def create_case(
    case_id: str = "CASE-TWILIO-001",
) -> Case:
    return Case(
        case_id=case_id,
        source="test",
        amount=5000,
        customer_reference="CUSTOMER-TWILIO-001",
        customer_phone=TEST_PHONE,
        failure_type=FailureType.SOFT_DECLINE,
        timestamp=datetime.now(),
    )


def seed_batch_result() -> None:
    case = create_case()

    batch_result_store.set_result(
        {
            "total": 1,
            "successful": 1,
            "failed": 0,
            "cases": [case],
            "results": [],
            "report": None,
        }
    )


def setup_function() -> None:
    batch_result_store._result = None
    seed_batch_result()


def teardown_function() -> None:
    batch_result_store._result = None


def test_twilio_voice_returns_twiml():

    response = client_post_twilio(
        "/api/twilio/voice",
        data={
            "From": TEST_PHONE,
            "To": TEST_TWILIO_NUMBER,
            "CallSid": "CA-TEST-001",
        },
    )

    assert response.status_code == 200

    assert (
        "application/xml"
        in response.headers["content-type"]
    )

    body = response.text

    assert "<Response>" in body

    # The current Twilio implementation uses
    # <Record>, not <Gather>.
    assert "<Record" in body

    assert 'action="/api/twilio/recording"' in body

    assert "CUSTOMER-TWILIO-001" in body


def test_twilio_voice_handles_unknown_customer():

    with patch(
        "app.api.routes._find_case_by_phone",
        return_value=None,
    ):

        response = client_post_twilio(
            "/api/twilio/voice",
            data={
                "From": "+919999999999",
                "To": TEST_TWILIO_NUMBER,
                "CallSid": "CA-TEST-002",
            },
        )

    assert response.status_code == 200

    assert (
        "application/xml"
        in response.headers["content-type"]
    )

    body = response.text

    assert "<Response>" in body
    assert "<Say" in body
    assert "<Hangup" in body


def test_twilio_recording_requires_recording_url():

    response = client_post_twilio(
        "/api/twilio/recording",
        data={
            "From": TEST_PHONE,
            "CallSid": "CA-TEST-003",
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "RecordingUrl is required."
    )


def test_twilio_recording_requires_call_sid():

    response = client_post_twilio(
        "/api/twilio/recording",
        data={
            "From": TEST_PHONE,
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == (
        "CallSid is required."
    )


def test_twilio_recording_accepts_valid_callback():

    fake_audio = b"fake-twilio-audio"

    class FakeResponse:
        status_code = 200
        content = fake_audio

    class FakeHTTPClient:

        async def __aenter__(self):
            return self

        async def __aexit__(
            self,
            exc_type,
            exc_value,
            traceback,
        ):
            pass

        async def get(self, url):

            assert url == (
                "https://example.com/recording.wav"
            )

            return FakeResponse()

    class FakeVoicePipeline:

        def process(
            self,
            input_audio,
            output_audio,
            context,
            session,
            case,
        ):

            assert input_audio.exists()

            assert (
                input_audio.read_bytes()
                == fake_audio
            )

            assert case.case_id == (
                "CASE-TWILIO-001"
            )

            output_audio.write_bytes(
                b"fake-response-audio"
            )

            return {
                "status": "completed",
                "case_id": case.case_id,
                "transcript": (
                    "Main abhi payment karunga."
                ),
                "response_text": (
                    "Bilkul ji, dhanyavaad."
                ),
                "audio_path": str(
                    output_audio
                ),
                "intent": None,
                "state": None,
                "action": None,
                "execution_result": None,
                "turn_count": 2,
                "error": None,
            }

    with patch(
        "app.api.routes.httpx.AsyncClient",
        return_value=FakeHTTPClient(),
    ), patch(
        "app.api.routes.create_voice_pipeline",
        return_value=FakeVoicePipeline(),
    ), patch(
        "app.api.routes.settings.voice_public_base_url",
        "https://public.example.com",
    ):

        response = client_post_twilio(
            "/api/twilio/recording",
            data={
                "From": TEST_PHONE,
                "CallSid": "CA-TEST-004",
                "RecordingUrl": (
                    "https://example.com/recording"
                ),
            },
        )

    assert response.status_code == 200

    assert "application/xml" in response.headers["content-type"]
    body = response.text
    
    assert "<Response>" in body
    assert "<Play>https://public.example.com/media/voice/" in body
    assert "<Record" in body
    assert 'action="/api/twilio/recording"' in body

def test_twilio_recording_processes_audio(
    tmp_path,
):

    fake_audio = b"fake-twilio-audio"

    class FakeResponse:

        status_code = 200
        content = fake_audio

    class FakeHTTPClient:

        async def __aenter__(self):
            return self

        async def __aexit__(
            self,
            exc_type,
            exc_value,
            traceback,
        ):
            pass

        async def get(self, url):

            assert url.endswith(
                ".wav"
            )

            return FakeResponse()

    class FakeVoicePipeline:

        def process(
            self,
            input_audio,
            output_audio,
            context,
            session,
            case,
        ):

            assert input_audio.exists()

            assert (
                input_audio.read_bytes()
                == fake_audio
            )

            assert case.case_id == (
                "CASE-TWILIO-001"
            )

            output_audio.write_bytes(
                b"fake-response-audio"
            )

            return {
                "status": "completed",
                "case_id": case.case_id,
                "transcript": (
                    "Main abhi payment karunga."
                ),
                "response_text": (
                    "Bilkul ji, dhanyavaad."
                ),
                "audio_path": str(
                    output_audio
                ),
                "intent": None,
                "state": None,
                "action": None,
                "execution_result": None,
                "turn_count": 2,
                "error": None,
            }

    with patch(
        "app.api.routes.httpx.AsyncClient",
        return_value=FakeHTTPClient(),
    ), patch(
        "app.api.routes.create_voice_pipeline",
        return_value=FakeVoicePipeline(),
    ), patch(
        "app.api.routes.settings.voice_public_base_url",
        "https://public.example.com",
    ):

        response = client_post_twilio(
            "/api/twilio/recording",
            data={
                "From": TEST_PHONE,
                "CallSid": "CA-TEST-005",
                "RecordingUrl": (
                    "https://example.com/recording"
                ),
            },
        )

    assert response.status_code == 200

    assert "application/xml" in response.headers["content-type"]
    body = response.text
    
    assert "<Response>" in body
    assert "<Play>https://public.example.com/media/voice/" in body
    assert "<Record" in body
    assert 'action="/api/twilio/recording"' in body

def test_twilio_voice_rejects_missing_signature():
    response = client_post_twilio(
        "/api/twilio/voice",
        data={
            "From": TEST_PHONE,
            "To": TEST_TWILIO_NUMBER,
            "CallSid": "CA-TEST-006",
        },
        signature=False
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Missing Twilio signature."

def test_twilio_voice_rejects_invalid_signature():
    response = client_post_twilio(
        "/api/twilio/voice",
        data={
            "From": TEST_PHONE,
            "To": TEST_TWILIO_NUMBER,
            "CallSid": "CA-TEST-007",
        },
        signature="invalid_signature_string"
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Invalid Twilio signature."

def test_twilio_voice_rejects_missing_auth_token():
    response = client_post_twilio(
        "/api/twilio/voice",
        data={
            "From": TEST_PHONE,
            "To": TEST_TWILIO_NUMBER,
            "CallSid": "CA-TEST-008",
        },
        auth_token=""
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Missing Twilio auth token configuration."