from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.audit.logger import AuditLogger
from app.providers.factory import create_stt_provider
from app.providers.intent_factory import create_intent_classifier
from app.providers.tts_factory import create_tts_provider
from app.providers.voice_factory import create_voice_llm
from app.services.conversation_orchestrator import (
    ConversationOrchestrator,
)
from app.services.razorpay_client import RazorpayClient
from app.services.voice_action_executor import (
    VoiceActionExecutor,
)
from app.services.voice_pipeline import VoicePipeline


def create_voice_pipeline(
    audit_logger: AuditLogger,
) -> VoicePipeline:

    guardrail_agent = GuardrailAgent()

    razorpay_client = RazorpayClient()

    execution_agent = ExecutionAgent(
        razorpay_client=razorpay_client,
        guardrails=guardrail_agent,
    )

    action_executor = VoiceActionExecutor(
        execution_agent=execution_agent,
        guardrail_agent=guardrail_agent,
        razorpay_client=razorpay_client,
    )

    orchestrator = ConversationOrchestrator(
        intent_classifier=(
            create_intent_classifier()
        ),
        llm=create_voice_llm(),
        action_executor=action_executor,
        audit_logger=audit_logger,
        guardrail_agent=guardrail_agent,
    )

    return VoicePipeline(
        stt=create_stt_provider(),
        tts=create_tts_provider(),
        orchestrator=orchestrator,
    )