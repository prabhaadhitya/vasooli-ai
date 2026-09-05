# Vasooli AI — Software Requirements Specification (All Versions)

Track: Razorpay AI Buildathon — AI Revenue Recovery

**This is the single master SRS file. All versions live here, oldest first. When a new version is provided, it gets appended below the previous one — this file is never split back apart.**

| Version | Based on | Status |
|---|---|---|
| v1.0 | PRD v1.0 | Pre-build spec |
| v2.0 | PRD v2.0 | Updated after Day-2 implementation |
| v3.0 | PRD v3.0 | Updated after Day-3 scope extension |

---
---

# VERSION 1.0

Based on: Vasooli AI PRD v1.0

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for Vasooli AI, an autonomous agent that detects, diagnoses, and recovers at-risk revenue (failed payments, abandoned checkouts, expired mandates, overdue receivables) through bounded, auditable actions — including outbound Hinglish voice calls. It translates the product goals defined in the PRD into concrete, verifiable software requirements for design and implementation.

### 1.2 Scope
The system will:
- Ingest at-risk revenue records from Razorpay test-mode APIs and/or a synthetic dataset
- Classify the root cause of each case
- Select and execute a bounded recovery action per case
- Conduct autonomous outbound voice calls in Hinglish for qualifying cases
- Enforce guardrails on every automated action
- Log every decision and action for audit purposes
- Report batch-level recovery metrics

The system will NOT (per PRD non-goals): process real/production payments, handle legal/collections escalation, support languages beyond Hinglish, provide merchant self-serve onboarding, or perform fraud detection.

### 1.3 Intended Audience
Developer(s) building the system (self), and the buildathon evaluation panel reviewing the architecture document.

### 1.4 Definitions & Acronyms
| Term | Meaning |
|---|---|
| At-risk case | A payment/invoice record representing potentially lost revenue |
| Diagnosis | The classified root cause of a failure |
| Recovery action | The chosen intervention: auto-retry, text nudge, or voice call |
| Guardrail | A hard rule that bounds or blocks an automated action |
| Audit trail | The persistent, timestamped log of all decisions and actions |
| STT / TTS | Speech-to-text / text-to-speech |
| Mandate | A recurring payment authorization (subscription/e-mandate) |

### 1.5 References
- Vasooli AI PRD v1.0 (parent document)
- Razorpay API documentation (test-mode: Payments, Payment Links, Mandates/Subscriptions, Invoices)

## 2. Overall Description

### 2.1 Product Perspective
Vasooli AI is a standalone agentic system that interfaces with Razorpay's test-mode APIs as its data and execution backend, and with a telephony provider (Twilio) plus a speech pipeline (STT/LLM/TTS) as its voice interaction layer. It is not a merchant-facing SaaS product in this build phase — it is a demonstrable, self-contained agent runnable end-to-end for the buildathon submission.

### 2.2 Product Functions (summary)
Detect at-risk revenue cases; diagnose root cause per case; route each case to a recovery channel; execute text-based nudges; execute outbound voice calls; capture consent and trigger payment recovery actions; enforce guardrails at every action point; log all activity to an audit trail; generate batch-level recovery reports.

### 2.3 User Classes
- Operator/Demo runner (the builder, acting as the merchant's admin) — initiates batch runs, views the dashboard/reports, configures guardrail thresholds.
- End customer (simulated) — receives text nudges or voice calls; for the buildathon, this role is simulated/tested rather than involving real third parties.

### 2.4 Operating Environment
Backend: Python and/or Node.js services (per component). Deployment: local/dev environment sufficient for demo; cloud hosting optional if time permits. External dependencies: Razorpay test-mode API, Twilio (or equivalent telephony), LLM provider API, STT/TTS provider(s).

### 2.5 Design & Implementation Constraints
Must use Razorpay test-mode APIs only (no production payment processing). Must complete and be demoable by the buildathon deadline. Voice pipeline provider choices are not finalized; system must be built so STT/LLM/TTS providers are swappable without rearchitecting (see FR-9 [Note: renumbered FR-18 in the actual FR list below]). Must produce a public GitHub repository as the deliverable artifact.

### 2.6 Assumptions & Dependencies
Razorpay test-mode APIs provide sufficient functionality to simulate failed payments, mandate failures, and invoice records (supplemented with synthetic data where the API doesn't support direct simulation). Telephony provider (Twilio) trial/test credentials are available for outbound calling. LLM, STT, and TTS provider(s) chosen will have API access available during the build window.

## 3. Functional Requirements
Each requirement is labeled FR-\<n\> with a priority: Must (MVP-critical), Should (important, not blocking), Could (stretch).

### 3.1 Detection
- **FR-1 (Must):** The system shall ingest at-risk revenue records from at least one source: Razorpay test-mode API responses and/or a synthetic seed dataset.
- **FR-2 (Must):** The system shall normalize all ingested records into a single internal case schema regardless of source or failure type, containing at minimum: case ID, amount, customer reference, failure type, timestamp, and retry history.
- **FR-3 (Should):** The system shall support ingesting a batch of 50 or more cases in a single run.

### 3.2 Diagnosis
- **FR-4 (Must):** The system shall classify every ingested case into exactly one of the defined failure types: soft decline, hard decline, checkout abandonment, mandate failure/expiry, overdue receivable.
- **FR-5 (Must):** The system shall produce a machine-readable diagnosis output (not free-form text) constrained to the defined failure-type set, to prevent inconsistent or hallucinated classifications.
- **FR-6 (Must):** The system shall assign an urgency/value score to each case based on defined signals (amount, recency, prior retry count).
- **FR-7 (Should):** The system shall log the reasoning basis for each diagnosis (which signals led to the classification) for audit purposes.

### 3.3 Decision & Routing
- **FR-8 (Must):** The system shall select exactly one recovery action per case from: silent auto-retry, text-based nudge, or outbound voice call.
- **FR-9 (Must):** The routing decision shall be governed by explicit, configurable threshold rules (e.g., amount thresholds, retry-count thresholds) rather than an opaque model decision alone.
- **FR-10 (Must):** The system shall log the routing decision and the specific rule/threshold that triggered it for every case.

### 3.4 Text-Based Recovery
- **FR-11 (Must):** The system shall be able to generate and simulate sending a payment-link/reminder nudge for cases routed to the text channel.
- **FR-12 (Should):** The system shall support at least one retry-with-nudge cycle before escalating a case to voice or human review.

### 3.5 Voice Recovery Agent
- **FR-13 (Must):** The system shall place an outbound call for cases routed to the voice channel, using a speech pipeline (STT + LLM reasoning + TTS).
- **FR-14 (Must):** The voice agent shall converse in Hinglish (mixed Hindi/English) and be able to: explain the specific reason for the failure, offer to retry immediately, offer to reschedule, and capture a promise-to-pay commitment.
- **FR-15 (Must):** The voice agent shall capture and log explicit customer consent before any payment action is triggered as a result of the call.
- **FR-16 (Must):** If a call does not connect (no answer, invalid number, technical failure), the system shall automatically fall back to the text-based nudge channel for that case rather than leaving it unresolved.
- **FR-17 (Must):** Every call shall produce a stored transcript accessible in the audit trail.
- **FR-18 (Should):** The system's STT, LLM, and TTS components shall be implemented behind interchangeable interfaces so the underlying provider/model can be upgraded without changing the surrounding system logic.

### 3.6 Execution
- **FR-19 (Must):** The system shall trigger the corresponding Razorpay test-mode API action (payment retry, mandate re-trigger, or payment link generation) only after either (a) explicit captured consent, or (b) the case falling within pre-approved auto-retry bounds.
- **FR-20 (Must):** The system shall record the outcome of every execution attempt (success, failure, reason) in the audit trail.

### 3.7 Guardrails
- **FR-21 (Must):** The system shall enforce a maximum number of retry attempts per case (default 3, configurable).
- **FR-22 (Must):** The system shall flag any case above a configurable amount threshold for human review before an automated action is executed on it.
- **FR-23 (Must):** The system shall immediately halt and escalate a case if the customer disputes the charge or explicitly declines further contact, during a voice call or otherwise.
- **FR-24 (Must):** The system shall enforce a configurable cooldown period between repeated contact attempts on the same case.
- **FR-25 (Must):** All guardrail threshold values shall be defined in a visible configuration (not hardcoded silently within logic), and shall be documented in the architecture doc.

### 3.8 Audit & Reporting
- **FR-26 (Must):** The system shall persist a case-level audit log containing: detection timestamp, diagnosis result and reasoning, routing decision, action(s) taken, outcome, and all relevant timestamps.
- **FR-27 (Must):** The system shall persist full call transcripts linked to their corresponding case ID.
- **FR-28 (Must):** The system shall generate a batch-level summary report containing: total amount at risk, total amount recovered, recovery rate (%), breakdown by failure type, breakdown by channel used, count of human escalations, and count/reasons of unresolved cases.
- **FR-29 (Should):** The system shall provide a dashboard or generated report view (UI or exported document) to present the batch-level summary and allow drill-down into individual case logs.

## 4. External Interface Requirements

### 4.1 User Interfaces
A minimal dashboard or generated report (web UI or static export) showing: batch summary metrics, case list with status, and per-case detail (diagnosis, action, transcript, outcome).

### 4.2 Hardware Interfaces
None beyond standard compute/network access; telephony handled via the Twilio API (no direct hardware/telephony line management required).

### 4.3 Software Interfaces
- Razorpay API (test-mode): Payments, Payment Links, Subscriptions/Mandates, Invoices endpoints.
- Telephony provider API (e.g., Twilio): outbound call initiation, call audio streaming.
- STT provider: audio-to-text transcription during live calls.
- LLM provider: diagnosis classification and conversational reasoning during calls.
- TTS provider: text-to-speech for agent's spoken responses.

### 4.4 Communications Interfaces
HTTPS for all API calls to Razorpay, telephony, and AI provider services. Real-time audio streaming for the duration of active voice calls.

## 5. Non-Functional Requirements

### 5.1 Performance
- **NFR-1:** The system shall process a batch of 50 cases through detection and diagnosis in a reasonable demo-appropriate time (target: under 2 minutes for non-voice stages).
- **NFR-2:** Voice call latency (customer speech → agent response) should remain low enough to sustain a natural conversational pace (target: sub-3-second response turnaround).

### 5.2 Reliability
- **NFR-3:** Any single case failing in the pipeline (e.g., a call failing to connect, an API call erroring) shall not halt processing of the rest of the batch.
- **NFR-4:** All guardrail checks (FR-21–25) shall be enforced with no exceptions, including under error conditions.

### 5.3 Explainability
- **NFR-5:** Every automated decision (diagnosis, routing, execution) shall have a human-readable reasoning trail retrievable from the audit log — no decision shall be a black box at demo time.

### 5.4 Security & Data Handling
- **NFR-6:** No real customer payment credentials or production financial data shall be used; test-mode and synthetic data only.
- **NFR-7:** API keys and provider credentials shall be stored via environment variables/secrets management, never committed to the public repository.

### 5.5 Maintainability
- **NFR-8:** STT, LLM, and TTS integrations shall be modular/swappable (see FR-18) to allow provider upgrades without full rebuilds.
- **NFR-9:** Guardrail thresholds and routing rules shall be externally configurable (e.g., a config file), not hardcoded across multiple files.

### 5.6 Usability
- **NFR-10:** The voice agent's Hinglish conversation shall be understandable and natural enough for a live demo audience to follow without subtitles, though transcripts should also be available.

## 6. System Architecture Reference
(Full narrative and diagram in the PRD, Section 9 — summarized here for traceability)
```
Detection Layer → Diagnosis Agent → Decision & Routing Agent
                                          ↓              ↓
                              Text Nudge / Auto-Retry   Voice Recovery Agent
                                          ↓                    ↓
                                    Execution Layer (Razorpay API)
                                          ↓
                            Guardrail Checks (at every step)
                                          ↓
                        Audit Log → Batch Reporting Dashboard
```
Each box above corresponds to functional requirements in Section 3 and shall be implemented as a distinct, testable module.

## 7. Data Requirements

### 7.1 Case Record Schema (minimum fields)
case_id, source (Razorpay API / synthetic), amount, customer_reference (anonymized/synthetic identifier), failure_type (raw signal, pre-diagnosis), timestamp, retry_history (count, prior actions).

### 7.2 Audit Log Schema (minimum fields)
case_id, diagnosis_result, diagnosis_reasoning, routing_decision, routing_rule_triggered, action_taken, action_outcome, transcript_reference (if voice call occurred), timestamps (detected_at, actioned_at, resolved_at).

### 7.3 Synthetic Dataset Requirements
Minimum 50 records. Realistic distribution across the five failure types, informed by documented real-world failure-rate patterns rather than arbitrary values. Range of amounts (small to large) to exercise guardrail thresholds.

## 8. Traceability Matrix (PRD → SRS)
| PRD Section | Corresponding SRS Requirements |
|---|---|
| 8.1 Detection Layer | FR-1, FR-2, FR-3 |
| 8.2 Diagnosis Agent | FR-4, FR-5, FR-6, FR-7 |
| 8.3 Decision & Routing Agent | FR-8, FR-9, FR-10 |
| 8.4 Voice Recovery Agent | FR-13–FR-18 |
| 8.5 Execution Layer | FR-19, FR-20 |
| 8.6 Guardrails | FR-21–FR-25 |
| 8.7 Audit & Reporting | FR-26–FR-29 |
| 11. Success Metrics | NFR-1, NFR-2, NFR-5 |

## 9. Open Items to Resolve Before Build
- Final provider selection for STT/LLM/TTS (deferred per PRD; interfaces must remain swappable per FR-18/NFR-8)
- Exact guardrail threshold defaults (amounts, retry counts, cooldown durations)
- Exact synthetic dataset composition (ratio of the five failure types)
- Dashboard implementation approach (custom UI vs. generated report) given time constraints

---
---

# VERSION 2.0 — Updated after Day-2 implementation

Based on: Vasooli AI PRD v2.0

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for Vasooli AI. It has been updated after Day-2 implementation to reflect the actual built system: a voice recovery agent with explicit intent classification, a deterministic action-policy layer, a conversation state machine, guardrail-integrated execution, and Razorpay payment verification — not just the original STT→LLM→TTS voice loop.

### 1.2 Scope
The system will:
- Ingest at-risk revenue records from Razorpay test-mode APIs and/or a synthetic dataset
- Classify the root cause of each case
- Select and execute a bounded recovery action per case
- Conduct autonomous outbound voice conversations in Hinglish for qualifying cases, including classifying customer intent, maintaining conversation state, applying a deterministic action policy, validating against guardrails, executing permitted actions (including Razorpay payment-link creation and payment-status verification), and generating context-aware, verified responses
- Enforce guardrails on every automated action, in both text and voice channels
- Log every decision, action, and conversation turn for audit purposes
- Report batch-level recovery metrics

The system will NOT (per PRD non-goals, confirmed after Day 2): process real/production payments, provide live outbound telephony (Twilio wiring pending), handle legal/collections escalation, support languages beyond Hinglish, provide merchant self-serve onboarding, perform fraud detection, or route to a live human agent queue (it flags for human review only).

### 1.3 Intended Audience
Developer(s) building the system (self), and the buildathon evaluation panel reviewing the architecture document.

### 1.4 Definitions & Acronyms
| Term | Meaning |
|---|---|
| At-risk case | A payment/invoice record representing potentially lost revenue |
| Diagnosis | The classified root cause of a failure |
| Recovery action | The chosen intervention: auto-retry, text nudge, or voice call |
| Guardrail | A hard rule that bounds or blocks an automated action |
| Audit trail | The persistent, timestamped log of all decisions, actions, and conversation turns |
| STT / TTS | Speech-to-text / text-to-speech |
| Mandate | A recurring payment authorization (subscription/e-mandate) |
| Customer intent | The classified meaning of a customer's utterance, from a fixed taxonomy |
| Action policy | The deterministic (non-LLM) rule set mapping intent → permitted action |
| Conversation state | The current stage of a multi-turn voice conversation, from a fixed state set |
| Verified outcome | A real, checked result from Razorpay (not an LLM-inferred or customer-claimed result) |
| Recovery context | The structured business data (case, amount, customer, failure type, payment link) given to the voice agent |

### 1.5 References
- Vasooli AI PRD v2.0 (parent document)
- Razorpay API documentation (test-mode: Payments, Payment Links, Mandates/Subscriptions, Invoices)
- Day-2 implementation delta notes (internal)

## 2. Overall Description

### 2.1 Product Perspective
Vasooli AI is a standalone agentic system that interfaces with Razorpay's test-mode APIs as its data and execution backend, and with a voice pipeline (STT, LLM, TTS providers, currently Deepgram/Sarvam, Gemini, and ElevenLabs/Sarvam respectively, behind provider-abstraction interfaces) as its conversational layer. Telephony (Twilio) is planned but not yet wired to a live outbound line; the voice pipeline is fully functional and tested independent of that leg. It is not a merchant-facing SaaS product in this build phase.

### 2.2 Product Functions (summary)
Detect at-risk revenue cases; diagnose root cause per case; route each case to a recovery channel; execute text-based nudges; conduct outbound voice conversations, including (a) transcribing customer speech, (b) classifying customer intent, (c) maintaining conversation state and history, (d) determining a permitted action via deterministic policy, (e) validating that action against guardrails, (f) executing the action (including Razorpay payment-link creation and payment-status checks), (g) generating a verified, context-aware spoken response; enforce guardrails at every action point (text and voice); log all activity, including conversation-level detail, to an audit trail; generate batch-level recovery reports.

### 2.3 User Classes
Unchanged from v1.0: Operator/Demo runner, End customer (simulated).

### 2.4 Operating Environment
Backend: Python (FastAPI). Deployment: local/dev environment sufficient for demo; cloud hosting optional if time permits. External dependencies: Razorpay test-mode API, Gemini (LLM), Deepgram/Sarvam (STT), ElevenLabs/Sarvam (TTS), Groq (diagnosis-path LLM), Twilio (planned, not yet live).

### 2.5 Design & Implementation Constraints
Must use Razorpay test-mode APIs only (no production payment processing). Must complete and be demoable by the buildathon deadline. STT/LLM/TTS providers must remain swappable behind interfaces/factories (implemented — see Section 3.9). Must produce a public GitHub repository as the deliverable artifact.

### 2.6 Assumptions & Dependencies
Razorpay test-mode APIs provide sufficient functionality to simulate failed payments, mandate failures, invoice records, and to create/retrieve real payment links and statuses (confirmed working as of Day 2). Gemini, Deepgram/Sarvam, and ElevenLabs/Sarvam API access is available during the build window; a real Gemini quota-exhaustion event (429) was already encountered and is handled (see Section 3.10). Telephony provider (Twilio) trial/test credentials will be available when that integration is picked up.

## 3. Functional Requirements
Priority labels: Must / Should / Could. FR-1 through FR-29 are carried over from v1.0 (Day-1 scope); FR-30 onward are new, added after Day-2 implementation.

### 3.1 Detection
- **FR-1 (Must):** Ingest at-risk revenue records from at least one source: Razorpay test-mode API responses and/or a synthetic seed dataset.
- **FR-2 (Must):** Normalize all ingested records into a single internal case schema regardless of source or failure type, containing at minimum: case ID, amount, customer reference, failure type, timestamp, and retry history.
- **FR-3 (Should):** Support ingesting a batch of 50 or more cases in a single run.

### 3.2 Diagnosis
- **FR-4 (Must):** Classify every ingested case into exactly one of the defined failure types: soft decline, hard decline, checkout abandonment, mandate failure/expiry, overdue receivable.
- **FR-5 (Must):** Produce a machine-readable diagnosis output (not free-form text) constrained to the defined failure-type set. *[Implemented via Groq structured/schema-constrained output, verified working.]*
- **FR-6 (Must):** Assign an urgency/value score to each case based on defined signals (amount, recency, prior retry count).
- **FR-7 (Should):** Log the reasoning basis for each diagnosis for audit purposes.

### 3.3 Decision & Routing
- **FR-8 (Must):** Select exactly one recovery action per case from: silent auto-retry, text-based nudge, or outbound voice conversation.
- **FR-9 (Must):** The routing decision shall be governed by explicit, configurable threshold rules rather than an opaque model decision alone.
- **FR-10 (Must):** Log the routing decision and the specific rule/threshold that triggered it for every case.

### 3.4 Text-Based Recovery
- **FR-11 (Must):** Generate and simulate sending a payment-link/reminder nudge for cases routed to the text channel.
- **FR-12 (Should):** Support at least one retry-with-nudge cycle before escalating a case to voice or human review.

### 3.5 Voice Recovery Agent — Conversation Pipeline
- **FR-13 (Must):** Place an outbound voice conversation for cases routed to the voice channel, using a speech pipeline (STT + LLM reasoning + TTS).
- **FR-14 (Must):** Converse in Hinglish; explain the specific reason for the failure, offer to retry immediately, offer to reschedule, and capture a promise-to-pay commitment.
- **FR-15 (Must):** Capture and log explicit customer consent before any generic payment action is triggered as a result of the call. An explicit, direct customer request for a specific action (e.g. "send me the payment link") is itself treated as sufficient authorization for that specific action, per FR-35.
- **FR-16 (Must):** If a call does not connect, automatically fall back to the text-based nudge channel for that case.
- **FR-17 (Must):** Every call shall produce a stored transcript accessible in the audit trail.
- **FR-18 (Should):** STT, LLM, and TTS components shall be implemented behind interchangeable interfaces so providers can be upgraded without changing surrounding logic. *[Implemented — see FR-39.]*

### 3.6 Customer Intent Classification (new, Day 2)
- **FR-30 (Must):** Classify every customer utterance during a voice conversation into exactly one of a fixed intent taxonomy: CONFIRMS_PAYMENT, WANTS_PAYMENT_LINK, NEEDS_MORE_TIME, CANNOT_PAY, DISPUTES_PAYMENT, ASKS_WHY, DECLINES, PAYMENT_ALREADY_MADE, UNKNOWN.
- **FR-31 (Must):** Record an intent-confidence value alongside each classified intent for audit and debugging purposes.
- **FR-32 (Must):** Intent classification shall use structured/constrained LLM output limited to the fixed taxonomy, not free-form interpretation.

### 3.7 Action Policy (new, Day 2)
- **FR-33 (Must):** The system shall determine the permitted action from a classified customer intent using a deterministic, non-LLM policy layer. The LLM shall never directly decide or execute a payment action.
- **FR-34 (Must):** The action policy shall map, at minimum: confirms_payment → record_payment_commitment; wants_payment_link → create_payment_link; payment_already_made → check_payment_status; disputes_payment → escalate_to_human; cannot_pay → escalate_to_human; unknown → none.
- **FR-35 (Must):** An explicit, direct customer request for a specific action shall be treated as sufficient authorization for that specific action without requiring a separate generic consent flag (e.g. wants_payment_link executing create_payment_link directly).

### 3.8 Conversation State & History (new, Day 2)
- **FR-36 (Must):** Maintain an explicit conversation state (e.g. START, DISCUSSING_PAYMENT, PAYMENT_COMMITMENT, PAYMENT_LINK_REQUESTED) for each voice session, transitioning based on classified customer intent.
- **FR-37 (Must):** Retain full conversation history per session (session_id, case_id, state, ordered turns with role and content) so that responses are generated with awareness of prior turns.
- **FR-38 (Must):** Maintain a structured Recovery Context per case (case_id, customer_name, amount, currency, failure_type, urgency_score, value_score, retry_count, recovery_status, payment_link, payment_link_id) accessible to the voice agent, without exposing internal system fields to the customer.

### 3.9 Provider Abstraction (new, Day 2)
- **FR-39 (Must):** STT, TTS, and voice-LLM integrations shall each be implemented behind a provider interface (STTProvider, TTSProvider, VoiceLLM), with provider selection made via a factory rather than hard-coded instantiation. *[Implemented and verified — current providers are Deepgram/Sarvam (STT), Gemini (LLM), ElevenLabs/Sarvam (TTS).]*

### 3.10 Execution & Payment Verification (new/expanded, Day 2)
- **FR-19 (Must, expanded):** Trigger the corresponding Razorpay test-mode API action only after either (a) explicit captured consent or an explicit direct request per FR-35, or (b) the case falling within pre-approved auto-retry bounds. Execution shall route through a dedicated VoiceActionExecutor → guardrail check → ExecutionAgent → Razorpay path; the LLM shall never call Razorpay directly.
- **FR-20 (Must):** Record the outcome of every execution attempt (success, failure, reason) in the audit trail.
- **FR-40 (Must):** When a customer requests a payment link, create a real Razorpay test-mode payment link, store the returned payment_link and payment_link_id in the case's Recovery Context, and communicate the link back to the customer.
- **FR-41 (Must):** When a customer claims a payment has already been made (PAYMENT_ALREADY_MADE intent), the system shall NOT accept the claim as true. It shall retrieve the real payment status from Razorpay via check_payment_status, normalize it, and respond to the customer only with the verified status.
- **FR-42 (Must):** Normalize Razorpay's raw payment-link statuses into business-level statuses: created → pending; cancelled/expired → failed; plus paid and not_found as applicable.
- **FR-43 (Must):** Never generate a spoken or written confirmation of payment success without a verified paid status from Razorpay.

### 3.11 Guardrails (Must, integrated into voice execution per Day 2)
- **FR-21 (Must):** Enforce a maximum number of retry attempts per case (default 3, configurable).
- **FR-22 (Must):** Flag any case above a configurable amount threshold for human review before an automated action is executed on it.
- **FR-23 (Must):** Immediately halt and escalate a case if the customer disputes the charge or explicitly declines further contact, during a voice call or otherwise. *[Now enforced within the voice action-policy/guardrail path via disputes_payment and DECLINES intents, not only in the text channel.]*
- **FR-24 (Must):** Enforce a configurable cooldown period between repeated contact attempts on the same case.
- **FR-25 (Must):** All guardrail threshold values shall be defined in a visible configuration, not hardcoded silently within logic.

### 3.12 Audit & Reporting
- **FR-26 (Must, expanded):** Persist a case-level audit log containing: detection timestamp, diagnosis result and reasoning, routing decision, action(s) taken, outcome, and all relevant timestamps.
- **FR-27 (Must):** Persist full call transcripts linked to their corresponding case ID.
- **FR-28 (Must):** Generate a batch-level summary report containing: total amount at risk, total amount recovered, recovery rate (%), breakdown by failure type, breakdown by channel used, count of human escalations, and count/reasons of unresolved cases.
- **FR-29 (Should):** Provide a dashboard or generated report view to present the batch-level summary and allow drill-down into individual case logs.
- **FR-44 (Must, new):** Conversation-level audit records shall additionally capture: customer_intent, intent_confidence, agent_response, routing_decision, routing_rule_triggered, action_taken, action_outcome. *[Verified with a real logged record: intent payment_already_made, routing decision and action check_payment_status, outcome pending.]*
- **FR-45 (Must, new):** A failure in the audit-logging layer shall never interrupt or break the live customer conversation; audit logging is secondary to the interaction itself.

### 3.13 Failure Handling (new, Day 2)
- **FR-46 (Must):** External provider failures (Razorpay, STT, TTS, LLM/orchestration) shall each be captured as a distinct, named failure status (e.g. failed, stt_failed, tts_failed, orchestration_failed) rather than allowed to raise an unhandled exception.
- **FR-47 (Must):** On an orchestration or provider failure, the customer shall receive a safe, generic response, while the underlying technical error is preserved separately for developer diagnostics only.

## 4. External Interface Requirements

### 4.1 User Interfaces
A minimal dashboard or generated report showing: batch summary metrics, case list with status, and per-case detail (diagnosis, action, transcript with intent/action annotations per turn, outcome).

### 4.2 Hardware Interfaces
None beyond standard compute/network access; telephony will be handled via the Twilio API once wired.

### 4.3 Software Interfaces
- Razorpay API (test-mode): Payments, Payment Links (create + retrieve, verified live), Subscriptions/Mandates, Invoices endpoints.
- Telephony provider API (Twilio, planned): outbound call initiation, call audio streaming.
- STT provider(s): Deepgram/Sarvam, behind STTProvider interface.
- LLM provider(s): Gemini for voice conversation (VoiceLLM interface); Groq for the non-conversational diagnosis path.
- TTS provider(s): ElevenLabs/Sarvam, behind TTSProvider interface.

### 4.4 Communications Interfaces
HTTPS for all API calls. Real-time audio streaming for the duration of active voice calls (once telephony is wired).

## 5. Non-Functional Requirements

### 5.1 Performance
- **NFR-1:** Process a batch of 50 cases through detection and diagnosis in under 2 minutes for non-voice stages.
- **NFR-2:** Voice conversation latency should remain sub-3-second response turnaround.

### 5.2 Reliability
- **NFR-3:** Any single case failing in the pipeline shall not halt processing of the rest of the batch.
- **NFR-4:** All guardrail checks (FR-21–25, FR-33–35) shall be enforced with no exceptions, including under error conditions.
- **NFR-11 (new):** External-provider failures shall be isolated so they degrade gracefully rather than crash the conversation or the batch (see FR-46/47). *[Validated against a real Gemini 429 quota-exhaustion event.]*
- **NFR-12 (new):** Audit-logging failures shall never propagate into or interrupt the live customer conversation (see FR-45).

### 5.3 Explainability
- **NFR-5:** Every automated decision (diagnosis, routing, execution, and now intent classification and action-policy decisions) shall have a human-readable reasoning trail retrievable from the audit log.

### 5.4 Security & Data Handling
- **NFR-6:** No real customer payment credentials or production financial data shall be used.
- **NFR-7:** API keys and provider credentials shall be stored via environment variables/secrets management.

### 5.5 Maintainability
- **NFR-8:** STT, LLM, and TTS integrations shall be modular/swappable (FR-39). *[Implemented via provider interfaces and factories.]*
- **NFR-9:** Guardrail thresholds and routing rules shall be externally configurable.

### 5.6 Usability
- **NFR-10:** The voice agent's Hinglish conversation shall be understandable and natural for a live demo audience without subtitles, though transcripts should also be available.

### 5.7 Trustworthiness (new, Day 2)
- **NFR-13:** The system shall never assert a claim (particularly payment success) to the customer without first verifying it against an authoritative source (Razorpay). Treated as a hard reliability/trust requirement (see FR-41, FR-43).

## 6. System Architecture Reference
(Full narrative and diagram in the PRD v2.0, Section 9 — the Recovery Case → Recovery Context → Voice Pipeline → STT → Intent Classifier → Conversation State Machine → Action Policy → VoiceActionExecutor → Guardrail → ExecutionAgent → Razorpay/Human Review → Verified Outcome → Voice LLM → TTS → Audit Logger flow.)

---
---

# VERSION 3.0 — Updated after Day-3 scope extension

Based on: Vasooli AI PRD v3.0

## 1. Introduction

### 1.1 Purpose
This SRS specifies the software requirements for Vasooli AI through Day 3. Sections retained from v2.0 (FR-1–FR-47, NFR-1–NFR-13) describe the Day-1/Day-2 detection, diagnosis, routing, voice-conversation, execution, guardrail, and audit system, all implemented and verified. This version adds the Day-3 requirements: a case-lifecycle model, a RecoveryOrchestrator coordination layer, a reporting engine, a REST API surface, and a React merchant dashboard.

### 1.2 Scope
Unchanged core scope from v2.0, plus: the system shall coordinate the complete lifecycle of a recovery case through a dedicated orchestration layer, expose that lifecycle and its outcomes through a versioned REST API, and present it through a merchant-facing dashboard including a case list, case detail view, conversation intelligence view, and agent decision timeline.

Still explicitly out of scope: production telephony (Twilio), production WhatsApp/SMS, production database migration/deployment/auth, a live human-agent queue, non-Hinglish languages, and — new for Day 3 — LangChain, LangGraph, Kafka, Redis, microservices, Kubernetes, or additional LLMs without concrete justification.

### 1.3–1.5
Unchanged from v2.0 (audience, definitions, references), with these definitions added:
| Term | Meaning |
|---|---|
| Recovery case lifecycle | The explicit state a case occupies (NEW, DIAGNOSED, ... RECOVERED/FAILED, etc.) |
| RecoveryOrchestrator | The Day-3 component coordinating a case's full lifecycle across existing agents |
| RecoveryResult | The structured, high-level per-case result object consumed by the frontend |
| Verified outcome | A case-lifecycle outcome reached only via a real Razorpay-verified status, never a customer claim alone |
| Idempotency | Protection against duplicate recovery actions on repeated/accidental requests |

## 2. Overall Description
Unchanged from v2.0 (Sections 2.1–2.6), with one addition: the system now includes a React frontend consuming a FastAPI REST API as a first-class part of the product, not an optional add-on. Design constraint added: RecoveryOrchestrator must not duplicate the responsibilities of any existing agent (Detection, Diagnosis, Routing, Guardrails, ConversationOrchestrator, Action Policy, VoiceActionExecutor, ExecutionAgent, Payment Status) — it coordinates them.

## 3. Functional Requirements — Day 1/Day 2 (FR-1–FR-47)
Unchanged from SRS v2.0 (see v2.0 section above for full text). Summary of what's covered: detection and normalization (FR-1–3), diagnosis with constrained output (FR-4–7), routing (FR-8–10), text recovery (FR-11–12), voice conversation pipeline (FR-13–18), intent classification (FR-30–32), action policy (FR-33–35), conversation state/history (FR-36–38), provider abstraction (FR-39), execution and payment verification (FR-19–20, FR-40–43), guardrails (FR-21–25), audit (FR-26–29, FR-44–45), failure handling (FR-46–47).

**Amendment to FR-23 / guardrail enforcement, based on Day-2 code review:** FR-23 requires the system to halt on dispute/decline. Implementation review found the guardrail check in VoiceActionExecutor was being invoked without the real dispute/decline signal from the conversation, and the cooldown guardrail (FR-24) was implemented but never invoked. FR-23 and FR-24 are hereby amended to require: (a) the dispute/decline guardrail check must receive the actual signal derived from the current conversation state (e.g. state in DISPUTED/DECLINED) on every invocation, not a default; (b) once a case/session enters a disputed or declined state, all further automated actions on that case must be blocked for the remainder of the session, not only the triggering turn; (c) the cooldown guardrail must be invoked as part of the routing/execution path before any outreach action, matching how the retry-limit guardrail is already wired. This amendment is scoped as Day-3 prerequisite work (see Section 4.1, FR-48–FR-50 below) since it is naturally implemented as part of RecoveryOrchestrator's guardrail step.

## 4. Functional Requirements — Day 3 (new)

### 4.1 Guardrail Wiring Fix (prerequisite)
- **FR-48 (Must):** The customer-response guardrail check shall be invoked with the real disputed and declined_contact values derived from the current conversation/case state on every call site, never with default values.
- **FR-49 (Must):** Once a case enters a DISPUTED or CUSTOMER_DECLINED lifecycle state, the RecoveryOrchestrator shall block all further automated recovery actions on that case for the remainder of the session, regardless of subsequent customer intent.
- **FR-50 (Must):** The outreach-cooldown guardrail shall be invoked as part of the recovery routing/execution path before any outreach action is taken, consistent with how the retry-limit guardrail is already enforced.

> **Implementation status note (added post-Day-3 code review, not part of the frozen spec text):** FR-48 and FR-50 are confirmed fixed and verified in the codebase — `check_customer_intent()` is wired with real per-turn signals, and `check_cooldown()` is invoked in `execution.py`. FR-49 is only **partially** satisfied: the per-turn block works, but there is no session-level memory of a prior dispute/decline (see `Vasooli-AI-Status-and-Gaps.md`, Section 2.1, for the full gap writeup and fix shape). This note documents actual implementation status against the frozen requirement — it does not change the requirement itself.

### 4.2 Recovery Case Lifecycle
- **FR-51 (Must):** Every recovery case shall carry an explicit lifecycle state from a fixed set: NEW, DIAGNOSED, RECOVERY_PLANNED, OUTREACH_PENDING, IN_CONVERSATION, PAYMENT_COMMITMENT, CUSTOMER_RESPONSE, PAYMENT_PENDING, PAYMENT_VERIFICATION, RECOVERED, FAILED, DISPUTED, ESCALATED, CUSTOMER_DECLINED.
- **FR-52 (Must):** Lifecycle state transitions shall be driven by verified system events (diagnosis completed, routing decided, guardrail result, customer intent, execution outcome, payment verification result) — never advanced directly by an unverified customer claim.
- **FR-53 (Must):** A case shall only reach RECOVERED via a verified paid status from Razorpay. A customer claiming payment was made shall, at most, move the case to PAYMENT_VERIFICATION pending the real check, consistent with FR-41.

### 4.3 RecoveryOrchestrator
- **FR-54 (Must):** The system shall provide a RecoveryOrchestrator component exposing a case-level operation (conceptually process_case(case)) that coordinates: loading/creating recovery context, running diagnosis, determining the recovery route, applying guardrails, executing the permitted strategy (auto-retry, text nudge, voice call, payment-link creation, payment-status check, or escalation), tracking the outcome, updating the case lifecycle state, and recording an audit entry at each meaningful transition.
- **FR-55 (Must):** RecoveryOrchestrator shall invoke ConversationOrchestrator for voice-driven cases rather than reimplementing conversation handling; it shall not duplicate the responsibilities of Detection, Diagnosis, Routing, Guardrails, Action Policy, VoiceActionExecutor, ExecutionAgent, or Payment Status.

> **Implementation status note:** confirmed via direct code review that `RecoveryOrchestrator.process_case()` (planning: diagnosis → routing → audit) and `execute_recovery()` (execution: guardrails → execution agent → lifecycle transition → audit) are both implemented and match this responsibility split. However, `execute_recovery()` is called from the batch pipeline (`pipeline.py`) with `customer_consented=False` and never invokes `VoicePipeline`/`ConversationOrchestrator` — meaning FR-55's intent ("invoke ConversationOrchestrator for voice-driven cases") is not yet wired end-to-end through the orchestrator; the voice pipeline currently only runs via separate standalone scripts, disconnected from RecoveryOrchestrator and the API. See `Vasooli-AI-Status-and-Gaps.md`, Section 2.2, for the full gap writeup.

### 4.4 RecoveryResult
- **FR-56 (Must):** The system shall produce a structured RecoveryResult per case containing at minimum: case_id, status, diagnosis, routing_decision, guardrail_result, action, execution_result, payment_status, recovered_amount, escalation_required, reason, and relevant timestamps.

### 4.5 Idempotency
- **FR-57 (Must):** A repeated request for the same recovery action on a case with an already-active equivalent action shall not create a duplicate action; the system shall reuse or reference the existing action instead.
- **FR-58 (Must):** Payment-status verification shall be safe to invoke repeatedly on the same case without side effects or duplicate records.

### 4.6 Reporting Engine
- **FR-59 (Must):** Compute, from real case/action/audit data (never illustrative/mocked figures in the demo path): total cases, total amount at risk, total amount recovered, recovery rate, and breakdowns by failure type, recovery action, recovery channel, and case status.
- **FR-60 (Must):** Additionally compute operational metrics: voice conversations held, payment links created, payment claims verified, payments confirmed, payments pending, guardrail blocks, human escalations, provider failures, and unresolved cases.
- **FR-61 (Must):** Recovery rate shall be computed as (Recovered Amount ÷ Total Amount at Risk) × 100, and the exact set of cases/amounts included in numerator and denominator shall be documented in the implementation.

### 4.7 REST API Layer
- **FR-62 (Must):** Expose, at minimum: a recovery-run/trigger endpoint; a summary/metrics endpoint; a case-list endpoint; a case-detail endpoint; a per-case conversation endpoint returning intent/action-annotated history; a per-case audit endpoint; and a per-case chronological timeline endpoint. Exact route paths and response schemas are an implementation-time detail but must cover this functional surface.

> **Implementation status note:** implemented routes are `/api/run`, `/api/metrics`, `/api/cases`, `/api/cases/{id}`, `/api/cases/{id}/conversation`, `/api/cases/{id}/audit`, `/api/cases/{id}/timeline` — functionally equivalent to the FR-62 surface, though the exact path names differ cosmetically from the originally proposed `/api/recovery/run` / `/api/recovery/summary` naming shown in the Implementation Plan v3.0 project structure. No new endpoint currently exposes the voice pipeline (see FR-55 note above) — this is the recommended addition (e.g. `POST /api/cases/{case_id}/voice-turn`).

### 4.8 React Merchant Dashboard
- **FR-63 (Must):** The dashboard shall display, on its main view, headline recovery metrics (amount at risk, amount recovered, recovery rate, case count) sourced from the reporting engine (FR-59), plus breakdowns by failure type, channel, and outcome, plus a recent-cases view.
- **FR-64 (Must):** The dashboard shall provide a case list showing case ID, customer, amount, failure type, recovery channel, current status, action taken, and outcome.
- **FR-65 (Must):** The dashboard shall provide a case-detail view showing diagnosis, routing decision, guardrails applied, full conversation, actions taken, payment verification result, and final outcome for a selected case.
- **FR-66 (Must):** The dashboard shall provide a conversation intelligence view showing, per customer turn: the customer's message, the classified intent, the confidence score, the action taken as a result, and the outcome of that action.
- **FR-67 (Must):** The dashboard shall provide an Agent Decision Timeline: a chronological, step-by-step visual of a case's journey (detected, diagnosed, strategy selected, customer contacted, intent detected, action selected, guardrails checked, action executed, payment verified, outcome recorded).
- **FR-68 (Must):** A case where the customer claims payment was made but Razorpay verification returns a non-paid status shall be visibly displayed on the dashboard as PAYMENT_PENDING (or equivalent), never as RECOVERED.

> **Implementation status note:** confirmed via direct code review that `CaseDetail.jsx` correctly imports and renders `Conversation`, `Timeline`, and `Audit` components (FR-65/66/67 are wired, not orphaned).

### 4.9 Case-Lifecycle Error Handling
- **FR-69 (Must):** A provider failure (Razorpay, STT, LLM, TTS) occurring during any stage of the case lifecycle shall be reflected as a not verified/failure-appropriate case state, and shall never advance a case to RECOVERED. This extends FR-46/FR-47 from the conversation level to the case-lifecycle level.

### 4.10 Human Escalation Visibility
- **FR-70 (Must):** Cases reaching an escalation trigger (high-value threshold, customer dispute, guardrail violation, repeated failed recovery, provider uncertainty) shall be visibly and distinctly labeled as escalated in both the case list and case detail views.

## 5. Non-Functional Requirements — Day 3 additions
- **NFR-14 (Must):** RecoveryOrchestrator and the case-lifecycle model shall not introduce new infrastructure dependencies (message queues, distributed caches, container orchestration) beyond what Day 1/2 already use.
- **NFR-15 (Must):** Dashboard data shall be sourced from real backend state via the REST API at demo time; no mocked/placeholder data shall appear in the demo path (extends NFR-5's explainability requirement to the UI layer).
- **NFR-16 (Should):** API response times for summary/list/detail endpoints should remain fast enough for a smooth live demo (no specific numeric target set; assessed qualitatively during D3.12 integration testing).

All NFR-1–NFR-13 from SRS v2.0 remain in effect and are extended, where noted above (NFR-5 → NFR-15), to the dashboard layer.

## 6. System Architecture Reference
See PRD v3.0 Section 10 for the full Day-3 architecture diagram. Traceability: RecoveryOrchestrator (FR-54–56) sits above the Day-2 agents without replacing them; ConversationOrchestrator (FR-13–18, FR-30–39) is invoked by RecoveryOrchestrator for voice-driven cases, not duplicated by it — *implementation status: this invocation is not yet wired, see FR-55 note above.*

## 7. Data Requirements — Day 3 additions

### 7.1 RecoveryResult Schema (FR-56)
case_id, status, diagnosis, routing_decision, guardrail_result, action, execution_result, payment_status, recovered_amount, escalation_required, reason, timestamps.

### 7.2 Case Lifecycle State (FR-51)
One of: NEW, DIAGNOSED, RECOVERY_PLANNED, OUTREACH_PENDING, IN_CONVERSATION, PAYMENT_COMMITMENT, CUSTOMER_RESPONSE, PAYMENT_PENDING, PAYMENT_VERIFICATION, RECOVERED, FAILED, DISPUTED, ESCALATED, CUSTOMER_DECLINED.

### 7.3 Reporting Aggregate Schema (FR-59–61)
total_cases, total_at_risk, total_recovered, recovery_rate, breakdowns by failure_type, recovery_action, recovery_channel, case_status; operational counts as listed in FR-60.

All Day-1/2 data schemas (Sections 7.1–7.5, SRS v2.0) remain unchanged and in effect.

## 8. Traceability Matrix — Day 3
| PRD Section | Corresponding SRS Requirements |
|---|---|
| 9.1 RecoveryOrchestrator | FR-54, FR-55 |
| 9.2 Recovery Case Lifecycle | FR-51, FR-52, FR-53 |
| 9.3 Verified Recovery Outcomes | FR-53, FR-68 |
| 9.4 RecoveryResult | FR-56 |
| 9.5 Idempotency | FR-57, FR-58 |
| 9.6 Reporting Engine | FR-59, FR-60, FR-61 |
| 9.7 REST API Layer | FR-62 |
| 9.8 React Merchant Dashboard | FR-63–FR-68 |
| 9.9 Error Handling | FR-69 |
| 9.10 Human Escalation Visibility | FR-70 |
| 12. Known open engineering item | FR-48, FR-49, FR-50 |

(Day-1/2 traceability matrix, SRS v2.0 Section 8, remains unchanged and in effect.)

## 9. Testing Strategy — Day 3
Per the frozen implementation sequence, every major feature gets tests before moving to the next layer:
- **Recovery lifecycle:** test_new_case, test_case_diagnosed, test_case_recovery_planned, test_case_in_conversation, test_case_payment_pending, test_case_recovered, test_case_escalated
- **Recovery orchestrator:** test_soft_decline_recovery, test_high_value_escalation, test_guardrail_block, test_voice_recovery, test_payment_link_recovery, and — new, closing the gap noted in Section 3 — test_dispute_blocks_further_action, test_decline_blocks_further_action, test_cooldown_enforced
- **Verification:** test_customer_payment_claim, test_pending_payment, test_paid_payment, test_failed_payment
- **Reporting:** test_total_cases, test_total_at_risk, test_total_recovered, test_recovery_rate, test_failure_breakdown, test_channel_breakdown
- **API:** test_summary_endpoint, test_cases_endpoint, test_case_detail_endpoint, test_timeline_endpoint
- **Frontend:** manual UI validation plus API integration validation (no automated frontend test suite required for buildathon scope)

> **Implementation status note:** 165/165 tests confirmed passing via direct test-suite run. `test_dispute_blocks_further_action`-equivalent coverage for the multi-turn/session-level case is confirmed still missing (see FR-49 note above).

## 10. Day-3 Acceptance Criteria
**Backend:** recovery lifecycle exists; RecoveryOrchestrator coordinates the complete case flow; existing agents remain independently testable; payment verification updates the case outcome; duplicate actions are protected; audit records the full lifecycle; reporting produces real metrics; APIs expose dashboard data; provider failures remain safe at the case-lifecycle level; the dispute/decline/cooldown guardrail gap (Section 3 amendment) is closed and covered by tests.

**Frontend:** React dashboard runs and displays real backend data; case list, case detail, conversation history, intent/action/outcome visibility, recovery timeline, and recovery metrics all work.

**End-to-end:** a single demoable flow — failed payment → diagnosis → recovery decision → voice interaction → customer intent → action → Razorpay → verification → case outcome → audit → dashboard — is fully traceable from detection to display.

## 11. What Is Explicitly NOT Yet Implemented (updated)
Carried from SRS v2.0 Section 9, plus Day-3 additions: production telephony, production WhatsApp/SMS, production DB/deployment/auth, live human-agent queue, non-Hinglish languages — and, new for Day 3: LangChain, LangGraph, Kafka, Redis, microservices, Kubernetes, additional LLMs without concrete justification. These are explicitly out of scope, not oversights.

## 12. Change Log
- **v3.0:** Added Day-3 FR-48–FR-70 and NFR-14–16; amended FR-23/FR-24 per Day-2 guardrail-wiring finding; added post-review implementation-status notes under FR-49, FR-55, FR-62, FR-65, and Section 9 to record actual verified state against the frozen spec (these notes are traceability annotations, not spec changes).
- **v2.0:** Added FR-30–FR-47 and NFR-11–13 for the Day-2 voice conversation pipeline (intent classification, action policy, conversation state, provider abstraction, payment verification, failure handling).

---
---

# VERSION 4.0

Based on: Vasooli AI PRD v4.0

## 1. Scope delta
This version amends the routing model, adds a real SMS provider, and adds the API/UI surface required for a fully clickable, terminal-free end-to-end demo. Nothing in FR-1–FR-70 is removed except where explicitly amended below.

## 2. Amendments to existing requirements
- **FR-8 (amended):** The system shall select exactly one recovery action per case from: **silent auto-retry, or voice conversation with SMS-delivered payment link.** (Previously: auto-retry, text-nudge, or voice — text-nudge as an independent channel is retired.)
- **FR-11 (retired):** Text-based payment-link/reminder nudge as a standalone channel no longer exists as a distinct requirement; its only surviving function — payment-link delivery — is absorbed into FR-73 below.
- **FR-12 (retired):** No standalone text-nudge cycle exists to retry through.
- **FR-9/FR-10 (unchanged in intent, reduced in surface):** the routing decision remains explicit, configurable, and logged with the specific rule that triggered it — now over two branches instead of three.
- All of FR-21–FR-25 (retry cap, high-value threshold, dispute/decline halt, cooldown, visible configuration) are explicitly confirmed **unaffected** by this amendment.

## 3. New Functional Requirements

### 3.1 Two-Branch Routing
- **FR-71 (Must):** The routing decision shall resolve to exactly one of two outcomes: `silent_auto_retry` (no customer contact) or `voice_with_sms_link` (voice conversation, with SMS used solely to deliver a payment link created during that conversation).
- **FR-72 (Must):** A case shall route to `silent_auto_retry` only if it is a soft decline with no prior retry attempt recorded; all other cases shall route to `voice_with_sms_link`, subject to the existing guardrails in FR-21–25.

### 3.2 SMS Provider (new real integration)
- **FR-73 (Must):** The system shall implement a real SMS-sending integration (Twilio) behind a provider interface, consistent with the existing STTProvider/TTSProvider/VoiceLLM pattern.
- **FR-74 (Must):** When a payment link is created during a voice conversation (per FR-40), the system shall also send that link via SMS to the customer, in addition to speaking it. SMS delivery of the link is mandatory for `voice_with_sms_link` cases where a link is created; SMS is never sent as an independent outreach message on its own.

### 3.3 No-Terminal End-to-End Operability
- **FR-75 (Must):** The system shall expose a case-creation endpoint accepting manually entered case data, which immediately runs the created case through the full recovery pipeline (diagnosis → routing → guardrails → execution). This supplements, and does not replace, the existing batch-run endpoint (FR-62). *Rationale: without live Razorpay production webhook access, manual case creation is the mechanism for exercising the full pipeline honestly with real cases, through the same processing path a webhook-triggered case would use — not a separate or simplified demo path. It remains a useful capability even after production webhook access exists, for testing specific edge cases on demand.*
- **FR-76 (Must):** The system shall expose a conversation-turn endpoint reachable from the dashboard, allowing an operator to conduct a full recovery conversation (customer utterance in, classified intent/action/verified response out) without any CLI or terminal interaction. A text-based implementation (operator types the customer's utterance) satisfies this requirement.
- **FR-77 (Could, stretch):** The conversation interface may additionally support in-browser audio (recording customer speech, playing back synthesized TTS audio) once FR-76 is functional. This is explicitly not required to satisfy the "no terminal" goal.
- **FR-78 (Must):** SMS sending (FR-74) shall be triggered automatically as part of the same recovery-execution flow already initiated from the dashboard (batch run or single-case creation) — never requiring a separate manual or command-line step.

## 4. Non-Goals (confirmed/added for v4.0)
- Production WhatsApp and email integration — documented as planned expansion, not built in this version.
- Live outbound telephony (actually dialing a real phone number) remains out of scope, unchanged from v2.0/v3.0 — the conversation endpoint (FR-76) is a browser/dashboard-based substitute for the demo, not a telephony integration.

## 5. Traceability — What Blocks FR-75/76/78 Today
Direct code review (see `Vasooli-AI-Status-and-Gaps.md` and the discussion preceding this version) confirms none of the following exist yet:
- No route or endpoint invokes `VoicePipeline`/`ConversationOrchestrator` — the voice pipeline is only reachable via standalone CLI scripts. This blocks FR-76 entirely.
- No SMS/Twilio code exists anywhere in the codebase — confirmed via direct search. This blocks FR-73/74/78.
- No case-creation endpoint exists. This blocks FR-75.
- `agents/routing.py` still implements the three-branch decision from SRS v2.0/v3.0, not the two-branch model in FR-71/72.
- The session-level dispute/decline persistence gap (SRS v3.0 FR-49 implementation-status note) remains open, independent of this version's scope, and should still be closed.

## 6. Change Log
- **v4.0:** Amended FR-8 and retired FR-11/FR-12 for two-branch routing; added FR-71–FR-78 covering SMS provider integration, SMS-as-link-delivery, case-creation endpoint, and the conversation-turn endpoint required for a terminal-free demo; confirmed retry-limit/high-value/dispute-decline/cooldown guardrails (FR-21–25) are unaffected; documented exactly what in the current codebase blocks each new requirement.

---
---

# VERSION 5.0

Based on: Vasooli AI PRD v5.0

## 1. Scope delta
This version adds three requirements groups implementing the three finalized USP features. Nothing in FR-1–FR-78 is removed or amended.

## 2. New Functional Requirements

### 2.1 Restraint Ledger
- **FR-79 (Must):** The reporting engine shall compute, for each batch, the total amount associated with cases where an automated recovery action was available but not taken, broken down by the specific reason: dispute halt, decline halt, high-value human-review threshold, or cooldown block.
- **FR-80 (Must):** The dashboard's main view shall display this restrained amount as a headline metric with equal visual prominence to the recovered amount and recovery rate (FR-63), not as a secondary or drill-down-only figure.
- **FR-81 (Should):** The case list and case detail views shall visibly tag any case counted in the Restraint Ledger with its specific restraint reason, consistent with how escalated cases are already tagged (FR-70).

### 2.2 Systemic Failure Circuit Breaker
- **FR-82 (Must):** Before any per-case guardrail or outreach action runs for a batch or newly-created case, the system shall evaluate the freshly-diagnosed cohort for a correlated-failure-signature spike: an unusual concentration of cases sharing the same decline code, issuer, or failure signature within a defined short window.
- **FR-83 (Must):** If a correlated-failure-signature spike is detected, the system shall automatically pause all customer-facing outreach (voice, SMS) for every case in the affected cohort and flag the cohort for human review as a probable systemic issue, in preference to individually contacting each affected customer.
- **FR-84 (Must):** The circuit-breaker check is a cohort-level (population) guardrail, evaluated separately from and prior to all existing per-case guardrails (FR-21–25); it does not replace or modify any of them.
- **FR-85 (Should):** A cohort paused by the circuit breaker shall be visibly and distinctly labeled in the dashboard, separate from individually-escalated cases (FR-70), so an operator can distinguish "many customers individually need review" from "one probable systemic issue affecting many customers at once."

### 2.3 Guardrail Backtest / Policy Impact Preview
- **FR-86 (Must):** The system shall expose a mechanism for replaying a completed batch's actual case data against a proposed (not-yet-live) guardrail or routing threshold configuration, without applying that configuration's effects to any real case.
- **FR-87 (Must):** The backtest result shall report, per proposed change, which historical cases would have received a different routing decision or guardrail outcome under the new configuration versus the configuration actually in effect when they ran.
- **FR-88 (Should):** The dashboard shall provide a UI for configuring a proposed threshold change and viewing its backtest result before the operator chooses to apply it live.
- **FR-89 (Must):** Running a backtest shall never modify any live case, guardrail configuration, or audit record — it is strictly a read-only simulation against historical data.

## 3. Traceability
| Feature | FRs |
|---|---|
| Restraint Ledger | FR-79, FR-80, FR-81 |
| Systemic Failure Circuit Breaker | FR-82, FR-83, FR-84, FR-85 |
| Guardrail Backtest / Policy Impact Preview | FR-86, FR-87, FR-88, FR-89 |

## 4. Non-Goals confirmed for v5.0
The following USP concepts were researched and explicitly rejected — not from lack of engineering merit, but because research confirmed they already exist in the market (in some cases more extensively than proposed) or carry a genuine safety concern: human-in-the-loop escalation co-pilot with dossier/approval buttons, ISO decline-code-based differentiated retry strategy, dynamic settlement/partial-payment/EMI negotiation, dual-token voice-based anti-phishing link verification (retired specifically for a customer-safety concern — see PRD v5.0 Section 1), payroll/liquidity-cycle-aware retry timing (retired specifically because the "zero competitor" framing was directly contradicted by evidence found in research).

## 5. Hardening Requirements (not new USPs — strengthening existing audit infrastructure)

### 5.1 Tamper-Evident Audit Chain
- **FR-90 (Should):** Each audit log entry shall include a hash of the previous entry, forming a verifiable chain; any modification to a past entry shall be detectable by chain verification.
- **FR-91 (Should):** The system shall expose a chain-verification check confirming the audit log has not been altered since entries were written.

### 5.2 Causally-Linked Recovery Chain
- **FR-92 (Should):** For each recovered case, the system shall link (not merely co-locate) the sequence of events that produced the recovery: detection event → intervention action (voice/SMS) → customer action (link interaction, verbal commitment) → verified settlement (Razorpay confirmation), so the causal path is directly traceable rather than inferred from adjacent timestamps.

## 6. Change Log
- **v5.0:** Added FR-79–FR-89 for the Restraint Ledger, Systemic Failure Circuit Breaker, and Guardrail Backtest features; documented the researched-and-rejected USP set as explicit non-goals with reasons. Added FR-90–FR-92 hardening the existing audit trail (tamper-evident hash chain, explicit causal linkage) after further research rounds confirmed no additional standalone USP survived verification.

---
*(Next version appends below this line. Do not create a new file — this is the single master SRS.)*
