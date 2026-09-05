from pathlib import Path

from app.audit.logger import AuditLogger
from app.audit.storage import AuditStorage
from app.agents.detection import DetectionAgent
from app.agents.diagnosis import DiagnosisAgent
from app.agents.execution import ExecutionAgent
from app.agents.guardrails import GuardrailAgent
from app.agents.routing import RoutingAgent
from app.agents.circuit_breaker import SystemicCircuitBreaker
from app.orchestration.recovery_orchestrator import (
    RecoveryOrchestrator,
)
from app.providers.factory import create_diagnosis_llm
from app.reporting.batch_report import generate_batch_report
from app.services.razorpay_client import RazorpayClient


class VasooliPipeline:

    def __init__(self):

        data_path = (
            Path(__file__).parent
            / "data"
            / "seed_data.json"
        )

        # --------------------------------------------------
        # Detection
        # --------------------------------------------------

        self.detection_agent = DetectionAgent(
            data_path
        )

        # --------------------------------------------------
        # Diagnosis
        # --------------------------------------------------

        diagnosis_llm = create_diagnosis_llm()

        self.diagnosis_agent = DiagnosisAgent(
            diagnosis_llm
        )

        # --------------------------------------------------
        # Guardrails
        # --------------------------------------------------

        self.guardrail_agent = GuardrailAgent()

        # --------------------------------------------------
        # Routing
        # --------------------------------------------------

        self.routing_agent = RoutingAgent(
            guardrails=self.guardrail_agent
        )

        # --------------------------------------------------
        # Execution
        # --------------------------------------------------

        razorpay_client = RazorpayClient()

        self.execution_agent = ExecutionAgent(
            razorpay_client=razorpay_client,
            guardrails=self.guardrail_agent,
        )

        # --------------------------------------------------
        # Audit
        # --------------------------------------------------

        database_path = (
            Path(__file__).parent.parent
            / "vasooli_audit.db"
        )

        self.audit_storage = AuditStorage(
            database_path
        )

        self.audit_logger = AuditLogger(
            self.audit_storage
        )

        # --------------------------------------------------
        # Circuit Breaker
        # --------------------------------------------------
        
        self.circuit_breaker = SystemicCircuitBreaker(
            audit_logger=self.audit_logger,
        )

        # --------------------------------------------------
        # Recovery Orchestrator
        # --------------------------------------------------

        self.recovery_orchestrator = (
            RecoveryOrchestrator(
                diagnosis_agent=self.diagnosis_agent,
                routing_agent=self.routing_agent,
                execution_agent=self.execution_agent,
                guardrail_agent=self.guardrail_agent,
                audit_logger=self.audit_logger,
                circuit_breaker=self.circuit_breaker,
            )
        )

    def run(self):

        cases = self.detection_agent.detect()

        print(
            f"Detected {len(cases)} cases."
        )

        successful = 0
        failed = 0

        results = []

        # --------------------------------------------------
        # Process every case
        # --------------------------------------------------

        for index, case in enumerate(
            cases,
            start=1,
        ):

            try:

                # Diagnosis + routing + planning
                planned_result = (
                    self.recovery_orchestrator
                    .process_case(case)
                )

                # Execute planned recovery action.
                #
                # Customer-facing actions such as
                # text/voice may remain consent-gated.
                result = (
                    self.recovery_orchestrator
                    .execute_recovery(
                        case=case,
                        recovery_result=planned_result,
                    )
                )

                results.append(result)

                successful += 1

                print(
                    f"[{index}/{len(cases)}] "
                    f"{case.case_id} -> "
                    f"{result.lifecycle_state.value}"
                )

            except Exception as error:

                failed += 1

                print(
                    f"[{index}/{len(cases)}] "
                    f"{case.case_id} -> "
                    f"FAILED: {error}"
                )

        # --------------------------------------------------
        # Batch reporting
        # --------------------------------------------------

        report = generate_batch_report(
            cases=cases,
            results=results,
            audit_logger=self.audit_logger,
        )

        print("\nPipeline completed.")
        print(
            f"Successful: {successful}"
        )
        print(
            f"Failed: {failed}"
        )

        print(
            f"Amount at risk: "
            f"₹{report.total_amount_at_risk:.2f}"
        )

        print(
            f"Amount recovered: "
            f"₹{report.total_amount_recovered:.2f}"
        )

        print(
            f"Recovery rate: "
            f"{report.recovery_rate:.2f}%"
        )

        return {
            "total": len(cases),
            "successful": successful,
            "failed": failed,
            "cases": cases,
            "results": results,
            "report": report,
        }