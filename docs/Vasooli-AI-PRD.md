# Vasooli AI — Product Requirements Document (All Versions)

Track: AI Revenue Recovery (Razorpay AI Buildathon)

**This is the single master PRD file. All versions live here, oldest first. When a new version is provided, it gets appended below the previous one — this file is never split back apart.**

| Version | Status |
|---|---|
| v1.0 | Draft for build planning (pre-build) |
| v2.0 | Updated after Day-2 implementation |
| v3.0 | Updated after Day-3 scope extension — Day 1 & 2 complete, Day 3 frozen scope |

---
---

# VERSION 1.0 — Draft for build planning

Status: Draft for build planning

## 1. Overview
Vasooli AI is an autonomous agent that detects revenue leaking from a merchant's payment flow — failed payments, abandoned checkouts, expired subscription mandates, and overdue receivables — diagnoses the root cause of each case, and executes a bounded, auditable recovery action. Where the case warrants it, recovery happens through a real outbound Hinglish voice call, not just an email or SMS nudge. Every action is logged, every action respects hard limits, and the system reports a measured, honest recovery rate across a batch rather than a single success story.

One-line pitch: An AI agent that finds lost revenue, figures out why it was lost, and gets it back — including by picking up the phone and talking to the customer in Hinglish.

## 2. Problem Statement
Revenue loss in payments is rarely one clean event. It happens across multiple failure points:
- A payment is attempted and declines (soft or hard decline)
- A customer starts checkout and abandons it before completing
- A recurring subscription mandate fails or silently expires
- A B2B invoice goes unpaid past its due date

Most merchants respond to all of these with the same blunt tool: a generic reminder email sent on a fixed schedule, regardless of why the payment actually failed. This recovers a minority of recoverable revenue. Treating every failure identically means the same message goes to someone whose card simply expired and someone who is actively trying to avoid paying — two cases that need entirely different handling.

## 3. Why Now
- Revenue recovery AI has a proven track record globally (documented recovery-rate improvements from ~30-40% with generic dunning to 65-80% with diagnosed, personalized recovery), so the category is validated, not speculative.
- Razorpay's own pilots and India's payment behavior (salary-cycle-driven retry windows, high comfort with voice/phone communication over typed text) create a specific, underserved gap: no major recovery tool currently leads with voice, and none are tuned to Indian retry timing patterns.
- Voice AI (speech-to-text, LLM reasoning, text-to-speech) has matured enough to run a real, natural Hinglish conversation autonomously — this wasn't practically buildable by a solo/small team even 18 months ago.

## 4. Goals
- Detect revenue-at-risk across multiple failure types from Razorpay (test-mode) data.
- Diagnose the specific root cause of each failure, not just flag "payment failed."
- Route each case to the correct recovery channel and action based on cause, value, and history.
- Execute an outbound Hinglish voice call as a first-class recovery channel for qualifying cases.
- Enforce hard guardrails on every automated action (retry limits, spend/action thresholds, escalation triggers).
- Produce a full audit trail: every decision, every action, every outcome, timestamped and explainable.
- Report a measured, batch-level recovery result: amount at risk, amount recovered, recovery rate, exceptions.

## 5. Non-Goals (explicitly out of scope for this build)
- Real production payment processing (test-mode Razorpay APIs only).
- Full-scale collections/legal escalation workflows for severely overdue B2B debt.
- Support for languages beyond Hindi/English (Hinglish) in this version.
- A merchant-facing self-serve onboarding flow (this is a demonstrated agent, not a polished SaaS product, for the buildathon scope).
- Real-time fraud detection (out of scope — this assumes the payment intent is legitimate, only the completion failed).

## 6. Users / Personas
- **Merchant (primary customer):** Wants recovered revenue with minimal manual chasing, and wants confidence the AI isn't acting recklessly with their customers or their money.
- **End customer / payer (recipient of recovery outreach):** Receives a reminder, a call, or a retry prompt. Needs the interaction to feel respectful, not aggressive, with an easy way to resolve or decline.
- **Buildathon panel (evaluator):** Needs to see a working, non-trivial system that clearly maps to "the bar" — explainability, boundedness, gating, audit trail, and a graceful failure case.

## 7. Failure Types Covered
| Failure type | Description | Typical cause |
|---|---|---|
| Soft decline | Payment attempted, temporarily failed | Network/gateway timeout, temporary bank issue |
| Hard decline | Payment attempted, failed decisively | Insufficient funds, expired/blocked card |
| Checkout abandonment | Customer started but didn't complete checkout | Distraction, hesitation, friction in flow |
| Mandate failure/expiry | Recurring subscription payment failed | Expired mandate, revoked authorization, insufficient funds at renewal |
| Overdue receivable | B2B invoice unpaid past due date | Oversight, cash flow delay, dispute |

## 8. Core Features

### 8.1 Detection Layer
- Pulls failed payment, abandoned checkout, mandate failure, and overdue invoice records from Razorpay test-mode APIs and/or a synthetic seed dataset built to mirror realistic patterns.
- Normalizes all records into a single "at-risk revenue" case format regardless of source type.

### 8.2 Diagnosis Agent
- Classifies each case into a specific failure type (see table above) using available signals (decline code, payment stage reached, time since due date, retry history).
- Assigns an urgency/value score to each case (recency, amount, customer history).
- Outputs a recommended channel and reasoning for that recommendation — this reasoning is what gets logged for explainability.

### 8.3 Decision & Routing Agent
- Given the diagnosis, selects one of the available recovery actions: silent automatic retry (no customer contact); payment-link / reminder nudge (text-based channel); outbound Hinglish voice call (for higher-value, repeat-failure, or previously-unresponsive cases).
- Decision logic and thresholds (e.g., "voice call only if amount > ₹X or 2+ prior failed nudges") are explicit and documented, not a black box.

### 8.4 Voice Recovery Agent
- Places an outbound call and conducts a natural Hinglish conversation covering: what happened (explains the specific failure reason); what the customer wants to do (retry now, reschedule, or commit to a promise-to-pay date); confirms consent before triggering any payment action.
- Full call transcript captured for the audit trail.
- Graceful fallback: if the call doesn't connect or the customer is unreachable, the case automatically routes to the text-based nudge channel instead of stalling.

### 8.5 Execution Layer
- On customer consent, triggers the actual Razorpay test-mode API call: payment retry, mandate re-trigger, or payment link generation.
- Never executes an action without either (a) explicit customer consent captured in the interaction, or (b) falling within pre-approved auto-retry bounds.

### 8.6 Guardrails / Compliance Layer
- Hard cap on retry attempts per case (default: 3).
- Spend/action threshold: cases above a configurable ₹ amount require flagging for human review before auto-action.
- Immediate stop-and-escalate if the customer disputes the charge or explicitly declines contact.
- Configurable outreach frequency limits (no repeated contact within a cooldown window) to avoid harassment-like behavior.
- All threshold values documented and adjustable, not hardcoded silently.

### 8.7 Audit & Reporting Layer
- Case-by-case log: detection time, diagnosis, chosen action, action outcome, timestamps.
- Full call transcripts stored and viewable.
- Batch-level summary report: total amount at risk; total amount recovered; recovery rate (%); breakdown by failure type and by channel used; count of cases escalated to human review; count of cases where recovery failed, with reason.

## 9. System Architecture (high level)
```
[Razorpay test-mode data / synthetic batch]
              ↓
      [Detection Layer]
              ↓
      [Diagnosis Agent] → (reasoning logged)
              ↓
   [Decision & Routing Agent] → (decision + thresholds logged)
        ↓            ↓
[Auto-retry /   [Voice Recovery Agent] → (transcript logged)
 Text nudge]         ↓
        ↓       [Consent captured?]
        ↓            ↓
      [Execution Layer] → (Razorpay API call)
              ↓
      [Guardrail checks at every step]
              ↓
      [Audit Log] → [Batch Reporting Dashboard]
```

## 10. Tech Stack
Note: not finalized — model/tooling choices will be upgraded to the best-performing available options once cost is not a constraint for the build. Below reflects the current working baseline, to be revisited during build planning.

| Layer | Current baseline | Notes |
|---|---|---|
| Speech-to-text | faster-whisper | May upgrade to a higher-accuracy hosted STT if quality demands it |
| LLM reasoning | Groq API (Llama 3.3 70B) | Open to upgrading to a stronger frontier model for better diagnosis/conversation quality |
| Text-to-speech | Edge TTS (pyttsx3 fallback) | May upgrade for more natural Hinglish voice quality |
| Telephony | Twilio | Outbound call infrastructure |
| Payments | Razorpay test-mode APIs | Core to the buildathon requirement |
| Orchestration | Multi-agent routing pattern (diagnosis → decision → execution agents) | Based on prior multi-agent orchestrator experience |
| Data | Synthetic batch of 50+ realistic at-risk revenue records | Needed since real merchant data isn't available in test-mode |
| Frontend/dashboard | TBD | For audit trail + batch reporting visualization |

## 11. Success Metrics (for the demo/submission)
- Batch size processed: 50+ synthetic at-risk revenue cases minimum
- Recovery rate achieved across the batch (reported honestly, including failures)
- At least one live, working outbound Hinglish voice call demonstrated
- 100% of actions traceable in the audit log
- At least one gracefully-handled failure case shown live (e.g., unreachable call → automatic fallback)
- Zero actions taken outside defined guardrail bounds during the demo run

## 12. Risks & Mitigations
| Risk | Mitigation |
|---|---|
| Telephony/voice pipeline breaks close to deadline | Build and test voice call flow early; keep text-nudge channel as a fully working fallback throughout |
| Synthetic data looks unrealistic to the panel | Base synthetic cases on documented real-world failure-rate patterns (decline %, abandonment %, mandate failure %) rather than arbitrary numbers |
| Scope creep (trying to cover too many failure types well) | Prioritize 2-3 failure types built deeply over 5 built shallowly (see build sequencing, next step) |
| LLM diagnosis reasoning is inconsistent/hallucinated | Constrain diagnosis to a fixed classification set with structured output, not free-form reasoning |
| Voice conversation sounds robotic/unnatural | Budget explicit time for prompt/persona tuning of the voice agent, not just pipeline wiring |

## 13. Submission Deliverables Checklist
- [ ] Public GitHub repository with working, runnable code
- [ ] Architecture document (this PRD + diagram)
- [ ] Working demo: batch in → diagnosis → routed action → at least one live voice call → recovered amount out → audit log visible
- [ ] Batch-level recovery report (honest numbers, not cherry-picked)
- [ ] 5-minute pitch covering: the problem, the "why now," the live demo, and the measured result
- [ ] Documented note on "what broke and how it was solved" during development

## 14. Open Questions for Build Planning (next step)
- Final model/provider choices for STT, LLM, and TTS
- Exact composition of the synthetic 50+ case batch (ratio of failure types)
- Exact guardrail threshold values (retry limits, spend caps, cooldown windows)
- Dashboard build: custom-built vs. minimal/lightweight approach given time constraints
- MVP cut line: which failure types and channels are must-have vs. stretch goals

---
---

# VERSION 2.0 — Updated after Day-2 implementation

Status: Day 1 & Day 2 complete; reflects actual built system, not just original plan

## 1. Overview
Vasooli AI is an autonomous agent that detects revenue leaking from a merchant's payment flow — failed payments, abandoned checkouts, expired subscription mandates, and overdue receivables — diagnoses the root cause of each case, and executes a bounded, auditable recovery action. Where the case warrants it, recovery happens through a real outbound Hinglish voice conversation, not just an email or SMS nudge.

As of Day 2, this is no longer a simple "voice chatbot." The voice agent now runs a full understand → decide → validate → execute → verify → respond → record loop: it classifies what the customer actually means, applies deterministic business rules (not the LLM directly) to decide what action is allowed, checks that action against guardrails, executes it through Razorpay, verifies the real outcome before ever confirming anything to the customer, and logs the entire interaction for audit.

One-line pitch: An AI agent that finds lost revenue, understands what the customer is telling it, takes only the actions it's allowed to take, verifies the truth before it speaks, and gets the money back — including by picking up the phone and talking to the customer in Hinglish.

## 2. Problem Statement
Revenue loss in payments is rarely one clean event. It happens across multiple failure points:
- A payment is attempted and declines (soft or hard decline)
- A customer starts checkout and abandons it before completing
- A recurring subscription mandate fails or silently expires
- A B2B invoice goes unpaid past its due date

Most merchants respond to all of these with the same blunt tool: a generic reminder email sent on a fixed schedule, regardless of why the payment actually failed, and regardless of what the customer says back. A tool that just talks at the customer — without listening, verifying, or acting correctly on what it hears — is not meaningfully better than a template email. The harder, more valuable problem is building an agent that can hold a real conversation, decide the right action from what the customer actually says, and never claim something is true (like "payment received") without checking.

## 3. Why Now
- Revenue recovery AI has a proven track record globally (documented recovery-rate improvements from ~30-40% with generic dunning to 65-80% with diagnosed, personalized recovery), so the category is validated, not speculative.
- Razorpay's own pilots and India's payment behavior (salary-cycle-driven retry windows, high comfort with voice/phone communication over typed text) create a specific, underserved gap: no major recovery tool currently leads with voice, and none are tuned to Indian retry timing patterns.
- Voice AI (speech-to-text, LLM reasoning, text-to-speech) has matured enough to run a real, natural Hinglish conversation autonomously, with deterministic guardrails around it — this wasn't practically buildable by a solo/small team even 18 months ago.

## 4. Goals
- Detect revenue-at-risk across multiple failure types from Razorpay (test-mode) data.
- Diagnose the specific root cause of each failure, not just flag "payment failed."
- Route each case to the correct recovery channel and action based on cause, value, and history.
- Execute an outbound Hinglish voice conversation as a first-class recovery channel for qualifying cases.
- Classify what the customer actually means (intent), and let deterministic policy — not the LLM alone — decide what happens next.
- Never confirm a payment, or any other claim, without verifying it against Razorpay first.
- Enforce hard guardrails on every automated action (retry limits, spend/action thresholds, escalation triggers, consent).
- Produce a full audit trail: every decision, every action, every conversation turn, every outcome, timestamped and explainable.
- Report a measured, batch-level recovery result: amount at risk, amount recovered, recovery rate, exceptions.

## 5. Non-Goals (explicitly out of scope for this build)
Confirmed still out of scope after Day 2:
- Real production payment processing (test-mode Razorpay APIs only)
- Production telephony integration / automated outbound calling infrastructure (Twilio wiring is planned but not yet live — calls are exercised through the voice pipeline directly, not yet dialed over a real phone line)
- Production WhatsApp/SMS delivery
- Full-scale collections/legal escalation workflows for severely overdue B2B debt
- A merchant-facing self-serve onboarding flow / full merchant dashboard
- Production database migration (SQLite is the audit store for this build)
- Real-time fraud detection
- Large-scale analytics
- Production-grade authentication/authorization
- Webhook-driven payment reconciliation
- Full human-agent escalation workflow (the system flags for human review; it does not yet route to a live human queue)
- Support for languages beyond Hindi/English (Hinglish) in this version

## 6. Users / Personas
- **Merchant (primary customer):** Wants recovered revenue with minimal manual chasing, and wants confidence the AI isn't acting recklessly with their customers, their money, or their claims.
- **End customer / payer (recipient of recovery outreach):** Receives a reminder, a call, or a retry prompt. Needs the interaction to feel respectful, not aggressive, with an easy way to resolve, dispute, or decline — and needs the agent to never wrongly tell them something was resolved when it wasn't.
- **Buildathon panel (evaluator):** Needs to see a working, non-trivial system that clearly maps to "the bar" — explainability, boundedness, gating, audit trail, and a graceful failure case.

## 7. Failure Types Covered
Unchanged from v1.0: soft decline, hard decline, checkout abandonment, mandate failure/expiry, overdue receivable (see v1.0 table above for full detail).

## 8. Core Features

### 8.1 Detection Layer
- Pulls failed payment, abandoned checkout, mandate failure, and overdue invoice records from Razorpay test-mode APIs and/or a synthetic seed dataset built to mirror realistic patterns.
- Normalizes all records into a single "at-risk revenue" case format regardless of source type.

### 8.2 Diagnosis Agent
- Classifies each case into a specific failure type using available signals (decline code, payment stage reached, time since due date, retry history).
- Assigns an urgency/value score to each case.
- Outputs a recommended channel and reasoning for that recommendation, using a constrained/structured LLM output — not free text — so the classification is always one of the defined failure types.

### 8.3 Decision & Routing Agent
- Given the diagnosis, selects one of the available recovery actions: silent automatic retry, payment-link/reminder nudge, or an outbound Hinglish voice conversation.
- Decision logic and thresholds are explicit and documented, not a black box.

### 8.4 Voice Recovery Agent — Full Conversation Pipeline
This is the most substantially upgraded feature since Day 1. The voice agent is no longer a simple STT → LLM → TTS loop. It now runs a structured pipeline:

`Audio → STT → Transcript → Intent Classification → Conversation State → Action Policy → Guardrail Validation → Action Execution → Verified Outcome → Response Generation → TTS → Audio → Audit`

Key capabilities:
- **Customer intent classification.** Every customer utterance is classified into one of a fixed set of intents: CONFIRMS_PAYMENT, WANTS_PAYMENT_LINK, NEEDS_MORE_TIME, CANNOT_PAY, DISPUTES_PAYMENT, ASKS_WHY, DECLINES, PAYMENT_ALREADY_MADE, UNKNOWN. This lets the system distinguish business situations that sound similar in casual conversation (e.g. "I'll pay now" vs. "send me the link" vs. "I already paid" are three different situations requiring three different actions).
- **Deterministic action policy.** The LLM understands the customer, but a fixed, non-LLM policy layer decides what the system is permitted to do in response. Example mappings: confirms_payment → record_payment_commitment; wants_payment_link → create_payment_link; payment_already_made → check_payment_status; disputes_payment / cannot_pay → escalate_to_human; unknown → none.
- **Conversation state machine.** Conversations move through explicit states (e.g. START → DISCUSSING_PAYMENT → PAYMENT_COMMITMENT, or DISCUSSING_PAYMENT → PAYMENT_LINK_REQUESTED), driven by the classified intent, rather than being treated as an unstructured back-and-forth. This makes multi-turn conversations deterministic and auditable.
- **Conversation history.** Each session retains session_id, case_id, state, and the full turn history (role, content), so responses are context-aware across the whole conversation rather than treating each message in isolation.
- **Payment-link creation, live.** When a customer explicitly asks for a payment link, the system creates a real Razorpay test-mode payment link, stores payment_link and payment_link_id in the case's recovery context, and speaks the link back to the customer.
- **Payment-status verification — never trust an unverified claim.** If a customer says "I already paid," the system does not simply accept that. It runs check_payment_status against Razorpay's real payment-link status and only tells the customer what is actually true. Example verified in testing: customer said (in Hindi) they had already paid; Razorpay's real status came back pending; the agent's spoken response correctly told the customer their payment was still showing as pending in the system — it did not falsely confirm receipt.
- **Payment-status normalization.** Razorpay's raw states are normalized into business-level statuses: created → pending; cancelled/expired → failed; plus paid and not_found.
- **Consent-aware execution.** A generic recovery action (an unsolicited retry or outreach) requires consent before executing. An explicit, direct customer request — e.g. "send me the payment link" — is itself treated as sufficient authorization for that specific action (wants_payment_link → create_payment_link executes without a separate consent flag), since the customer directly asked for it.
- **Graceful fallback.** If a call doesn't connect, the case automatically routes to the text-nudge channel rather than stalling.
- **Full transcript capture.** Every call produces a stored transcript accessible in the audit trail.

### 8.5 Execution Layer
Execution is no longer a direct LLM-to-Razorpay call. The path is:

`LLM/Intent → Action Policy → VoiceActionExecutor → Guardrails → ExecutionAgent → Razorpay`

The LLM never has direct, uncontrolled access to Razorpay. Every action passes through the deterministic policy layer and the guardrail layer before anything is executed, and the real result is captured back into the conversation before the agent responds to the customer.

### 8.6 Guardrail / Compliance Layer
Guardrails are now integrated directly into the voice execution flow, not just the text/auto-retry paths:
- Retry limit: retry_count >= maximum → block further automated retries.
- High-value threshold: amount > high_value_threshold → flagged for human review rather than auto-executed.
- Outreach cooldown: recent contact within the cooldown window → block additional contact.
- Customer dispute: a dispute intent → stop and route to human review.
- Customer contact refusal: a decline intent → stop outreach entirely.

### 8.7 Audit & Reporting Layer
- Case-by-case log: detection time, diagnosis, chosen action, action outcome, timestamps.
- Conversation-level audit records now also capture: customer_intent, intent_confidence, agent_response, routing_decision, routing_rule_triggered, action_taken, action_outcome.
- Full call transcripts stored and linked to case ID.
- Audit failures never break the customer conversation — audit logging is treated as secondary to the live interaction; if the audit write fails, the conversation still completes normally, and this is logged as a reliability requirement, not silently ignored.
- Batch-level summary report: total amount at risk, total amount recovered, recovery rate (%), breakdown by failure type and by channel used, count of human escalations, and count/reasons of unresolved cases.

## 9. System Architecture (updated, Day 2)
```
┌─────────────────────────────┐
│        Recovery Case        │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│      Recovery Context       │
│ case / amount / customer /  │
│ failure / payment link      │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│       Voice Pipeline        │
└──────────────┬──────────────┘
               ↓
        ┌─────────────┐
        │     STT     │
        └──────┬──────┘
               ↓
        Customer Text
               ↓
┌─────────────────────────────┐
│    Intent Classifier        │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│   Conversation State        │
│         Machine             │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│       Action Policy         │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│      VoiceActionExecutor    │
└──────────────┬──────────────┘
               ↓
          ┌─────────┐
          │Guardrail│
          └────┬────┘
               ↓
       ┌───────────────┐
       │ ExecutionAgent│
       └───────┬───────┘
               │
       ┌───────┴────────┐
       ↓                ↓
  Razorpay         Human Review
       │
       ↓
Payment Link / Status
       │
       ↓
┌─────────────────────────────┐
│     Verified Outcome        │
└──────────────┬──────────────┘
               ↓
┌─────────────────────────────┐
│       Voice LLM             │
│ Context + history + outcome │
└──────────────┬──────────────┘
               ↓
             TTS
               ↓
        Customer Audio
               ↓
       ┌──────────────┐
       │ Audit Logger │
       └──────┬───────┘
              ↓
        SQLite Audit DB
```

The key conceptual shift from the original plan: the LLM understands the customer, but a deterministic policy layer decides what the system is allowed to do, guardrails validate it, execution carries it out through Razorpay, the real result is verified, and only the verified result is ever communicated back to the customer. This is a materially stronger design than "AI talks to the customer."

## 10. Tech Stack (updated, Day 2 — real integrations in use)
The system uses a provider-abstraction layer (interfaces/factories) so no AI provider is hard-coded into the business logic. As of Day 2, the following are the providers actually in use, with the interface designed to swap in alternatives:

| Layer | Current provider in use | Notes |
|---|---|---|
| Speech-to-text | Deepgram / Sarvam (behind an STTProvider interface) | Selected via factory; other providers can be added without touching business logic |
| LLM reasoning & conversation | Gemini (behind a VoiceLLM interface) | A real Gemini 429 quota-exhaustion failure was encountered and handled gracefully during testing (see Section 11) |
| Text-to-speech | ElevenLabs / Sarvam (behind a TTSProvider interface) | Selected via factory |
| Diagnosis LLM (non-voice path) | Groq (Llama 3.3 70B), structured/constrained output | Unchanged from Day 1 baseline for the non-conversational diagnosis step |
| Telephony | Twilio | Still pending — not yet wired to a live outbound call; the voice pipeline itself is fully functional and tested independent of the telephony leg |
| Payments | Razorpay test-mode APIs | Payment-link creation and retrieval verified live; payment-status verification verified live |
| Orchestration | Multi-agent routing pattern (diagnosis → decision → execution agents), plus the new intent → state → policy → guardrail → execution voice pipeline | |
| Data | Synthetic batch of 50+ realistic at-risk revenue records | |
| Audit store | SQLite | Conversation and action audit records verified with real entries |
| Frontend/dashboard | React (planned for Day 3) | |

## 11. Reliability & Failure Handling (new section, Day 2)
Day 2 specifically validated failure handling as a first-class requirement, not an afterthought:
- **External-provider failure isolation:** if Razorpay is unavailable, the execution result is marked failed and the conversation continues safely rather than crashing.
- **STT / TTS / orchestration failure handling:** each failure mode is captured as a distinct status (stt_failed, tts_failed, orchestration_failed) rather than allowing an unhandled exception to surface to the customer.
- **Real-world validation:** a live Gemini quota failure (429 RESOURCE_EXHAUSTED) was encountered during testing. The original behavior would have crashed with an unhandled AttributeError. This was fixed so the pipeline instead returns a safe orchestration_failed status, shows the customer a safe generic message, and preserves the underlying technical error only for developer-facing diagnostics.
- **Audit-safety separation:** an audit-logging failure never breaks the live customer conversation — audit is secondary to the interaction itself.

## 12. Success Metrics (for the demo/submission)
- Batch size processed: 50+ synthetic at-risk revenue cases minimum
- Recovery rate achieved across the batch (reported honestly, including failures)
- At least one live, working outbound Hinglish voice conversation demonstrated, including a full intent → action → verification → response cycle
- A live demonstration of the "never trust an unverified claim" behavior (customer claims payment; system checks Razorpay; system reports the true status)
- 100% of actions and conversation turns traceable in the audit log
- At least one gracefully-handled failure case shown live (e.g. unreachable call → automatic fallback, or a provider failure → safe degraded response)
- Zero actions taken outside defined guardrail bounds during the demo run
- Automated test suite passing (117 tests passed as of Day 2)

## 13. Risks & Mitigations
| Risk | Mitigation |
|---|---|
| Telephony/voice pipeline breaks close to deadline | Voice pipeline is already built and tested independently of the Twilio telephony leg; text-nudge channel remains a fully working fallback |
| Synthetic data looks unrealistic to the panel | Synthetic cases based on documented real-world failure-rate patterns rather than arbitrary numbers |
| LLM diagnosis/intent reasoning is inconsistent or hallucinated | Diagnosis uses constrained/structured output; customer intent uses a fixed taxonomy; the LLM never directly decides or executes actions — a deterministic policy layer does |
| Agent falsely confirms something untrue (e.g. payment received) | Explicitly mitigated and tested: all payment claims are verified against Razorpay before the agent responds |
| Third-party AI provider outage (LLM/STT/TTS) mid-demo | Provider abstraction allows switching providers without code changes; failure states are handled gracefully rather than crashing |
| Voice conversation sounds robotic/unnatural | Persona/prompt tuning budgeted separately from pipeline wiring |

## 14. Submission Deliverables Checklist
- [ ] Public GitHub repository with working, runnable code
- [ ] Architecture document (this PRD + diagram)
- [ ] Working demo: batch in → diagnosis → routed action → at least one live voice conversation with intent/action/verification → recovered amount out → audit log visible
- [ ] Live demonstration of unverified-claim handling (customer says "I paid," system checks and reports the truth)
- [ ] Batch-level recovery report (honest numbers, not cherry-picked)
- [ ] 5-minute pitch covering: the problem, the "why now," the live demo, and the measured result
- [ ] Documented "what broke and how it was solved" — the Gemini 429 quota failure and its resolution is a strong candidate

---
---

# VERSION 3.0 — Updated after Day-3 scope extension

Status: Day 1 & Day 2 complete; Day 3 scope frozen below, not yet built

## 1. Overview
Vasooli AI is an autonomous agent that detects revenue leaking from a merchant's payment flow, diagnoses the root cause, and executes a bounded, auditable recovery action — including a real Hinglish voice conversation, live Razorpay payment-link creation, and independent payment-status verification before ever confirming anything to a customer.

Through Day 2, this became a genuine multi-stage voice engine: understand → decide → validate → execute → verify → respond → record. Day 3 does not add new AI capability on top of that engine — it wraps the existing agents in a RecoveryOrchestrator that manages the full lifecycle of a recovery case end-to-end, and exposes that lifecycle through a merchant-facing dashboard. The product moves from "a working set of backend agents" to "a complete, observable revenue-recovery product."

One-line pitch: An AI agent that finds lost revenue, diagnoses why it was lost, talks to the customer in Hinglish, takes only the actions it's allowed to take, independently verifies the outcome before claiming success, and shows the merchant exactly how every rupee was recovered.

## 2. Problem Statement
(Unchanged from v2.0.) Revenue loss happens across multiple failure points — declines, abandonment, mandate failures, overdue receivables — and most merchants respond to all of them identically. Day 3 adds a second, related problem: even a good recovery engine is not a usable product until a merchant can see, case by case, what the AI did and why it can be trusted to have done it correctly. A black-box recovery agent, however effective, does not earn a merchant's confidence — a transparent one does.

## 3. Why Now
(Unchanged from v2.0 — recovery AI is a proven category, India-specific voice-first recovery is a real gap.) Day 3 adds: buildathon judges specifically reward systems that can be observed making controlled decisions, not just systems that produce a good outcome — an opaque agent and a transparent agent with identical results are not judged the same way.

## 4. Goals
Goals 1–9 are unchanged from v2.0 (detect, diagnose, route, converse, classify intent, verify before claiming, enforce guardrails, audit everything, report a measured recovery rate). Day 3 adds:
- Coordinate the full lifecycle of a recovery case — from detection through diagnosis, routing, guardrails, customer interaction, verification, and final outcome — through a single orchestration layer, rather than leaving that coordination implicit across separate agents.
- Give every case an explicit, observable state (e.g. NEW → DIAGNOSED → RECOVERY_PLANNED → IN_CONVERSATION → PAYMENT_VERIFICATION → RECOVERED/FAILED), so the system's current understanding of any case is always inspectable, not inferred.
- Prevent duplicate or redundant recovery actions on the same case (idempotency).
- Expose real backend recovery data — not mocked data — through a REST API to a merchant-facing dashboard: summary metrics, case list, case detail, conversation history with intent/action annotations, and a chronological case timeline.
- Make the "never trust an unverified claim" behavior — Vasooli's core trust characteristic — visible and demonstrable at the dashboard level, not just in a backend log.

## 5. Non-Goals
Carried forward from v2.0 and confirmed still out of scope after Day 3 planning:
- Production telephony integration (Twilio) — the voice pipeline is complete and demoable independent of a live phone line; telephony can be added later without redesigning the core recovery engine.
- Production WhatsApp/SMS delivery, production database migration, production deployment, production-grade authentication/authorization, webhook-driven payment reconciliation.
- A full human-agent live queue — the system flags/escalates cases for review; it does not route to a staffed queue.
- Support for languages beyond Hinglish.

New non-goals confirmed for Day 3, to avoid architecture bloat: LangChain, LangGraph, Kafka, Redis, microservices, Kubernetes, any unnecessary distributed architecture, or additional LLMs without a concrete requirement. The existing specialized-agent architecture is sufficient — Day 3 is a coordination and observability layer over what already exists, not a rebuild.

## 6. Users / Personas
Unchanged from v2.0 (merchant, end customer/payer, buildathon panel), with one addition: the merchant now has a real UI (the dashboard) as their primary way of interacting with Vasooli's output, rather than reading raw logs.

## 7. Failure Types Covered
Unchanged from v2.0: soft decline, hard decline, checkout abandonment, mandate failure/expiry, overdue receivable.

## 8. Core Features (Day 1–2, unchanged)
Sections 8.1–8.7 from PRD v2.0 (Detection, Diagnosis, Routing, Voice Recovery Agent, Execution, Guardrails, Audit & Reporting) remain accurate and unchanged — see v2.0 section above for full detail. Day 3 does not modify these agents; it coordinates them.

## 9. Day-3 Features (new)

### 9.1 RecoveryOrchestrator
A new coordination layer, distinct from the existing ConversationOrchestrator. The distinction matters:
- **ConversationOrchestrator** (built in Day 2) manages a single conversation turn: intent → state → action → execution → response → audit, within one customer interaction.
- **RecoveryOrchestrator** (new, Day 3) manages the complete lifecycle of a recovery case, from detection through to a final, verified outcome — coordinating diagnosis, routing, guardrails, the chosen recovery strategy (including invoking the ConversationOrchestrator when the strategy is a voice call), payment verification, case-state transitions, and audit, without duplicating the responsibilities of any existing agent.

Responsibility boundaries are fixed as follows: Detection identifies the opportunity; Diagnosis determines the cause; Routing selects the strategy; Guardrails decide whether an automated action is permitted; ConversationOrchestrator handles the voice conversation; Action Policy maps intent to action; VoiceActionExecutor executes voice-driven actions; ExecutionAgent executes the recovery action; Payment Status verifies the outcome; RecoveryOrchestrator coordinates the whole case lifecycle; Reporting aggregates outcomes; the dashboard displays them.

### 9.2 Recovery Case Lifecycle
Every case now has an explicit state, not just an implicit one inferred from logs:

`NEW → DIAGNOSED → RECOVERY_PLANNED → OUTREACH_PENDING → IN_CONVERSATION → (PAYMENT_COMMITMENT or CUSTOMER_RESPONSE) → PAYMENT_PENDING → PAYMENT_VERIFICATION → RECOVERED or FAILED`, with DISPUTED, ESCALATED, and CUSTOMER_DECLINED as terminal/interruption states reachable at the appropriate points.

### 9.3 Verified Recovery Outcomes
The system distinguishes a customer's claim from a verified outcome. Supported outcomes: PAYMENT_RECOVERED, PAYMENT_COMMITTED, PAYMENT_PENDING, PAYMENT_FAILED, CUSTOMER_DISPUTED, CUSTOMER_DECLINED, HUMAN_ESCALATION. The governing rule, carried forward and now enforced at the case-lifecycle level rather than only the conversation level: a customer saying "I already paid" moves the case toward verification, never directly to RECOVERED — only a genuinely verified paid status from Razorpay can close a case as recovered.

### 9.4 RecoveryResult
A structured, high-level result object returned by the orchestrator for each case, so the frontend consumes one coherent object rather than reconstructing the recovery journey from scattered internal objects: case_id, status, diagnosis, routing_decision, guardrail_result, action, execution_result, payment_status, recovered_amount, escalation_required, reason, timestamps.

### 9.5 Idempotency and Duplicate Protection
The system must not create duplicate recovery actions on accidental repeat requests (e.g. a repeated "send me the payment link" within the same case should not create a second live payment link where one is already active), and payment-status verification must be safe to call repeatedly without side effects.

### 9.6 Reporting Engine
Derives real metrics from case/action/audit data — not illustrative numbers. Core metrics: total cases, total amount at risk, total amount recovered, recovery rate, with breakdowns by failure type, recovery action, recovery channel, and case status. Operational metrics: voice conversations held, payment links created, payment claims verified, payments confirmed, payments pending, guardrail blocks, human escalations, provider failures, unresolved cases.

Recovery rate is explicitly defined as: **Recovered Amount ÷ Total Amount at Risk × 100**, with the exact set of cases/amounts included in each term documented in the implementation so the metric is never ambiguous.

### 9.7 FastAPI REST API Layer
Exposes recovery data to the frontend: a run/trigger endpoint, a summary/metrics endpoint, a case-list endpoint, a case-detail endpoint, a per-case conversation endpoint (intent/action annotated), a per-case audit endpoint, and a per-case chronological timeline endpoint. Exact paths and response schemas are an SRS-level detail (see SRS v3.0).

### 9.8 React Merchant Dashboard
The dashboard answers the merchant's central question — how much revenue did Vasooli AI recover — immediately and prominently, then supports drill-down:
- **Main dashboard:** headline metrics (at risk, recovered, recovery rate, case count), plus recovery breakdowns by failure type, channel, and outcome, plus a recent-cases view.
- **Case list:** case ID, customer, amount, failure type, recovery channel, current status, action taken, outcome.
- **Case detail:** diagnosis, routing, guardrails applied, full conversation, actions taken, payment verification, final outcome.
- **Conversation intelligence view:** for each customer turn, shows the classified intent, confidence, the action taken as a result, and the outcome — making visible that the system is reasoning and acting in a controlled way, not just generating conversational text.
- **Agent Decision Timeline:** a chronological, step-by-step visual of a case's journey (detected → diagnosed → strategy selected → customer contacted → intent detected → action selected → guardrails checked → action executed → payment verified → outcome recorded). This is the single highest-value demo component — it is the concrete artifact that lets a panel see the agent's controlled decision-making rather than take it on faith.

### 9.9 Error Handling (carried forward, now case-lifecycle-scoped)
The Day-2 failure-isolation principles now apply at the case level too: an STT failure never fabricates a transcript; an LLM failure never fabricates an intent; a Razorpay failure sets payment status to "not verified," never "succeeded"; a TTS failure preserves the generated text response even if audio can't be produced. None of these failure states are allowed to silently advance a case to RECOVERED.

### 9.10 Human Escalation Visibility
Escalation triggers (high-value cases, customer disputes, guardrail violations, repeated failed recovery, provider uncertainty) are now visible at the case level in the dashboard, not just inferable from logs.

## 10. System Architecture (updated, Day 3)
```
                   VASOOLI AI
                         │
        ┌────────────────┴────────────────┐
        │                                 │
    CORE ENGINE                       MERCHANT UI
        │                                 │
 Detection                           Dashboard
 Diagnosis                           Case List
 Routing                             Case Detail
 Guardrails                          Timeline
 Voice                               Metrics
 Payment Actions                     Conversation
 Verification                        Audit View
 Audit
        │
        └──────────────┬──────────────────┘
                       │
                 FastAPI APIs
```

Case flow:
```
Recovery Case → Recovery Orchestrator
  → Detection / Diagnosis / Routing → Guardrails → Recovery Strategy
  → (Retry | Payment Link | Voice Conversation [STT → Intent → Action
     Policy → Guardrails → Action Executor])
  → Payment Verification → Case Outcome → Audit → Reporting
  → FastAPI REST API → React Dashboard
```

The Day-2 voice-conversation architecture (Section 9 of PRD v2.0) is unchanged and nests inside the "Voice Conversation" box above — RecoveryOrchestrator invokes ConversationOrchestrator, it does not replace it.

## 11. Tech Stack
Unchanged from v2.0 (Gemini, Deepgram/Sarvam, ElevenLabs/Sarvam, Groq, Razorpay test-mode, provider abstraction). Day 3 adds: React for the dashboard frontend (already planned), and confirms no new backend frameworks/infra (see Non-Goals — explicitly no LangChain/Kafka/Redis/microservices/Kubernetes).

## 12. Reliability & Failure Handling
Section 11 of PRD v2.0 is unchanged and now explicitly extends to case-lifecycle transitions (Section 9.9 above): a provider failure can move a case toward an escalation or a "not verified" state, but never toward RECOVERED.

**Known open engineering item carried into Day 3 planning:** a Day-2 code review identified that the customer dispute/decline guardrail check in VoiceActionExecutor is currently called without the real dispute/decline signal from the conversation (always defaults to "no dispute"), and the outreach-cooldown guardrail is implemented but never invoked anywhere in the codebase. Both are small, contained fixes rather than a redesign, and both map directly onto Day-3 work: RecoveryOrchestrator's guardrail step (Step 4 in Section 13.4) is the natural place to wire the real dispute/decline/cooldown signals through, rather than leaving them unenforced. This should be treated as a prerequisite fix within D3.1–D3.2, not a separate afterthought, since RecoveryOrchestrator's correctness depends on guardrails actually being enforced.

## 13. Day-3 Implementation Sequence (frozen)
D3.1 Recovery Case Lifecycle → D3.2 RecoveryOrchestrator (including the guardrail-wiring fix above) → D3.3 Outcome + Idempotency → D3.4 Reporting Engine → D3.5 FastAPI APIs → D3.6 React Dashboard → D3.7 Case List → D3.8 Case Detail → D3.9 Conversation Intelligence → D3.10 Agent Decision Timeline → D3.11 Audit/Reporting Integration → D3.12 End-to-End Integration Tests → D3.13 UI/UX Polish → D3.14 Buildathon Demo Validation.

(Full detail, including per-step responsibilities and the testing strategy, is in the Implementation Plan v3.0 and SRS v3.0.)

## 14. Success Metrics (updated for Day 3)
All Day-2 success metrics (Section 12, v2.0) still apply. Day 3 adds:
- The dashboard displays real backend data end-to-end: a batch run → dashboard summary → case list → case detail → conversation view → timeline, with no mocked or placeholder data in the demo path.
- The "never trust an unverified claim" behavior is demonstrable in the UI, not just in a backend transcript: a case where the customer claims payment and Razorpay returns pending should visibly show PAYMENT_PENDING, not RECOVERED, on the dashboard.
- At least one guardrail block, one human escalation, and one verified recovery are each visible as distinct, correctly-labeled cases in the case list.
- Recovery rate is computed from real case data and its formula is documented and consistent between the API and the dashboard.

## 15. Submission Deliverables Checklist
Unchanged from v2.0, with the demo now expected to walk through the dashboard (main metrics → case list → a case detail with its full Agent Decision Timeline) rather than only backend logs.

## 16. Change Log
- **v3.0** (post Day-3 scope extension): Added RecoveryOrchestrator as a distinct coordination layer above ConversationOrchestrator; added explicit recovery case lifecycle and RecoveryResult model; added idempotency/duplicate-protection requirement; added reporting engine with a documented recovery-rate formula; added FastAPI API surface and React merchant dashboard (main dashboard, case list, case detail, conversation intelligence view, Agent Decision Timeline); extended error-handling principles to case-lifecycle transitions; recorded the Day-2 guardrail-wiring gap (dispute/decline signal, cooldown enforcement) as a Day-3 prerequisite fix rather than letting it go undocumented; added explicit non-goals (LangChain/LangGraph/Kafka/Redis/microservices/Kubernetes) to bound Day-3 scope; froze the D3.1–D3.14 implementation sequence.
- **v2.0** (post Day-2): Voice conversation pipeline, intent classification, action policy, payment verification, provider abstraction, failure handling — see v2.0 section above for full detail.

---
---

# VERSION 4.0 — Two-branch routing, SMS-as-link-delivery, and no-terminal end-to-end demo

Status: Decided in planning discussion; not yet built

## 1. Overview (delta from v3.0)
Two related product decisions refine the recovery flow, and one new product requirement is added: the entire recovery journey — from a case entering the system to a completed, verified recovery — must be operable end-to-end through the dashboard UI, with no terminal or command-line interaction required to demonstrate it.

## 2. Decision: Routing simplifies from three branches to two
Text-nudge is retired as a standalone recovery channel. Routing now selects exactly one of:
- **Silent auto-retry** — no customer contact at all. Reserved for cases where a quiet retry is sufficient, e.g. a first-time soft decline with no prior retry history.
- **Voice call + SMS for the payment link** — for every other case (hard declines, checkout abandonment, mandate failures, overdue receivables, and any soft decline that already failed a silent retry). SMS is not an independent nudge channel here — its only job is delivering the payment link generated during the voice conversation, since a spoken URL is not something a customer can reliably write down.

All existing guardrails are unchanged and remain fully independent of this channel decision: retry-attempt cap, high-value human-review threshold, dispute/decline halt, outreach cooldown. None of these were about channel selection and none are affected by collapsing three branches into two.

This decision retires FR-12 ("support at least one retry-with-nudge cycle") from SRS v2.0 — there is no longer a standalone text-nudge cycle to retry through.

## 3. Decision: no waiting period before escalating to voice
An earlier idea (message first, wait 2-3 days, escalate to voice only if unresolved) is superseded. For voice-routed cases, the SMS goes out and the voice call is placed without a wait. This is actually more consistent with the product's original positioning ("voice-as-primary-channel, not last-resort") than the multi-day cascade would have been.

## 4. Decision: WhatsApp and email are documented, not built
Only SMS (via Twilio) gets a real integration in this build. WhatsApp and email are documented in the submission as planned expansions, built on the same provider-interface pattern already used for STT/TTS/LLM — the claim is credible specifically because the interface is already provider-agnostic, not because it's a bare promise.

## 5. New requirement: fully clickable end-to-end demo, no terminal
The product must be demoable entirely through the dashboard: creating or selecting a case, running it through diagnosis/routing/guardrails, conducting the recovery interaction, and seeing the verified outcome — without running a CLI script at any point. This requires:
- **A case-creation form** in the UI (the "manual input" idea) that adds a single case and immediately runs it through the pipeline, alongside — not replacing — the existing synthetic batch run. *Rationale, added after later clarification: this exists because live Razorpay production webhook access (real merchant failed-payment events) is not available in this build, so manual creation is how the full pipeline gets exercised honestly end to end, through the exact same processing path a webhook-triggered case would use — not a separate "demo" code path. It remains useful even after production webhook access exists, for deliberately testing specific edge cases on demand.*
- **A conversation interface reachable from the case detail view.** The recommended first version is a text-based chat box: the operator types what the customer says, and it runs through the real intent → policy → guardrail → execution → verified-response pipeline — the same logic a real call would exercise, just without requiring actual telephony or a terminal. Real in-browser audio (record customer speech, play back TTS) is a reasonable stretch goal once the text-chat version works, but is not required for a genuinely end-to-end clickable demo.
- **SMS firing automatically** as part of the same recovery-execution flow that's already triggered from the dashboard — not a separate manual step.

## 6. What is currently stopping a genuine no-terminal end-to-end demo
As of this version, direct code review confirms the following are still required before this goal is met — none of these exist in the codebase yet:
1. The voice/conversation pipeline is not reachable from the API or dashboard at all — it currently only runs via standalone CLI scripts (`run_voice_pipeline.py` and similar). This is the single largest blocker.
2. No SMS/Twilio integration exists in the codebase yet — this needs to be built from scratch, not adjusted from an existing implementation.
3. No case-creation endpoint or form exists — every case currently comes from the synthetic batch generator only.
4. The routing logic (`agents/routing.py`) still implements the original three-branch decision (auto-retry / text-nudge / voice) and needs to be rewritten for the two-branch model in Section 2 above.
5. The SMS-fires-when-a-payment-link-is-created behavior does not exist yet — this is new wiring inside the voice action executor.
6. Separately, and not new to this version: the session-level dispute/decline persistence gap (documented in `Vasooli-AI-Status-and-Gaps.md`, Section 2.1) remains open and should be closed regardless of this new work, since it's an independent correctness issue in the existing guardrail logic.

None of these are architecturally risky — they extend patterns (provider interfaces, existing REST endpoints, existing lifecycle states) that are already proven in the codebase — but all of them are real, unbuilt work, not configuration or wiring of something that already exists.

## 7. Change Log
- **v4.0:** Retired text-nudge as a standalone channel; routing simplified to silent-auto-retry vs. voice+SMS-for-link; superseded the multi-day escalation-cascade idea in favor of immediate voice+SMS; scoped WhatsApp/email as documented-only expansions; added the no-terminal end-to-end demo requirement and enumerated exactly what's missing to satisfy it.

---
---

# VERSION 5.0 — Three differentiating USP features (Restraint Ledger, Systemic Failure Circuit Breaker, Guardrail Backtest)

Status: Finalized in planning discussion; not yet built

## 1. Overview (delta from v4.0)
Following a competitive research pass across the AI revenue-recovery/dunning market (SaaS dunning platforms, Indian voice-AI collections vendors, Razorpay's own Agent Studio, and a direct buildathon peer submission), three features were identified, proposed, and — for each — specifically checked against real products before being finalized. All three passed direct verification: no equivalent was found marketed or documented anywhere in the researched market, with one noted exception (Section 4, below) where the closest prior art is in an adjacent fintech category rather than revenue recovery specifically.

These three replace the earlier-considered USP set (human-in-the-loop co-pilot, ISO decline-code intelligence, dynamic settlement/EMI negotiation, dual-token anti-phishing verification, payroll-liquidity-aware retry timing) — all of which research confirmed are already built and marketed by existing products (Stripe Smart Retries, Slicker, Juspay, Skit.ai, Shuttle, AceX, and others), in some cases more extensively than what was proposed. Two of the retired ideas (dual-token voice verification, payroll-liquidity retry timing) are retired for cause: the former risks reinforcing vishing-scam behavior patterns in customers, and the latter's "zero competitor" framing was directly contradicted by evidence found during research.

## 2. New Feature: Restraint Ledger
**What it does:** reports, as a headline dashboard metric alongside the recovery rate, the total amount the system deliberately did *not* pursue, broken down by reason — dispute, decline, guardrail threshold, cooldown. Every existing audit/compliance tool researched logs *actions taken and why they were permitted*; none report *money consciously left alone* as a first-class, quantified business number.

**Why it matters for this track specifically:** the track's evaluation bar names "compliant escalation, stopping rules" as co-equal to measured recovery. This makes stopping-rule compliance provable at a glance on the same dashboard screen as the recovery number, rather than something an evaluator would have to dig through audit logs to confirm.

**Data source:** no new capture is required — every guardrail block already writes an audit entry with a reason and case amount. This is a new aggregation/reporting view over data already logged.

## 3. New Feature: Systemic Failure Circuit Breaker
**What it does:** a population-level guardrail, distinct from all existing per-case guardrails, that runs once per batch before any per-case outreach begins. It scans the freshly-diagnosed cohort for a correlated-failure-signature spike (e.g., an unusual share of cases sharing the same decline code, or concentrated on one issuer/bank, within a short window) and — if found — automatically pauses customer-facing outreach for the entire affected cohort and flags it for human review as a probable systemic (not customer-side) issue, rather than confidently contacting every affected customer individually.

**Why it matters for this track specifically:** it is the clearest possible demonstration of "the right tool in the right place, and where you chose not to use one" applied at a new scale — protecting customers from being wrongly, confidently contacted en masse during the merchant's own system having a bad moment, not just protecting one disputed customer from being re-contacted.

**Confirmed gap in the market:** every gateway-outage-handling pattern found in research treats it as an infrastructure/ops concern (failover, SLAs, runbooks) — never as something the outreach AI itself detects and reacts to by pausing customer contact.

## 4. New Feature: Guardrail Backtest / Policy Impact Preview
**What it does:** before a guardrail or routing threshold change goes live (e.g. raising the high-value human-review amount), the merchant can replay the most recent batch's actual case data against the proposed new configuration and see exactly which historical cases would have changed outcome under the new rule — before trusting the change in production.

**Honest novelty caveat (unlike Sections 2 and 3 above):** the general technique — backtesting a draft rule against historical data before deployment — is proven, shipped prior art in an adjacent fintech category: card-issuing platform Lithic offers exactly this pattern for authorization/fraud rules. No evidence was found of this technique applied specifically to revenue-recovery or collections guardrails. The accurate framing for this feature is "first to bring a proven fintech risk-engineering pattern into the recovery-guardrail space," not "invented from nothing."

## 5. Hardening addition: tamper-evident, causally-linked audit trail
Not a fourth headline USP — a strengthening of the audit trail that already exists. Two additions: (a) each audit entry is cryptographically hash-chained to the previous one, so a past entry cannot be silently edited without breaking the chain — provable integrity, not just "trust that we logged it correctly"; (b) the causal chain of a recovery is made explicit and linked, not just a set of separately-timestamped log rows: detection → intervention (voice call/SMS) → customer action (link click, verbal commitment) → verified settlement (Razorpay webhook/status check), so a CFO or auditor can see the exact linked sequence that produced a claimed recovered amount, not infer it from adjacent log entries.

## 6. Change Log
- **v5.0:** Finalized three USP features after a dedicated competitive-research pass — Restraint Ledger (Section 2), Systemic Failure Circuit Breaker (Section 3), and Guardrail Backtest/Policy Impact Preview (Section 4, with an explicit novelty caveat). Retired the earlier-considered USP set (human-in-the-loop co-pilot, decline-code intelligence, dynamic settlement/EMI negotiation, dual-token anti-phishing verification, payroll-liquidity-aware retry timing) after direct research confirmed these already exist in the market, in some cases more extensively than proposed, and in one case (dual-token voice verification) carries a genuine customer-safety concern. Added a tamper-evident, causally-linked audit trail as a hardening of the existing audit system (Section 5) after further research rounds confirmed no other proposed USP survived verification.

---
*(Next version appends below this line. Do not create a new file — this is the single master PRD.)*
