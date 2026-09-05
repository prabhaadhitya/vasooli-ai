# Vasooli AI — Project Structure & Implementation Plan (All Versions)

**This is the single master Implementation Plan file. All versions live here, oldest first. When a new version is provided, it gets appended below the previous one — this file is never split back apart.**

| Version | Status |
|---|---|
| v1.0 | Original 3-day build plan (pre-build) |
| v2.0 | Updated after Day-2 implementation — Day 1 & 2 marked complete |
| v3.0 | Updated after Day-3 scope extension — frozen D3.1–D3.14 sequence |

---
---

# VERSION 1.0 — Original build plan

Locked decisions this plan is built on:
- Backend: Python only (FastAPI)
- Frontend: React, separate frontend/ folder, single repo
- Data: fully synthetic dataset for MVP
- Voice: mocked/simulated transcript first, real Twilio wired later
- Scope: all 5 failure types from day one
- LLM: Groq (Llama 3.3 70B) now, swappable interface for later upgrade
- No Docker — plain local run (venv + npm)
- Timeline: Day 1–3 = full build, Day 4–5 = real-world testing, then extra features if time remains

## 1. Project Structure
```
vasooli-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI app entrypoint
│   │   ├── config.py                    # guardrail thresholds, env/settings loader
│   │   │
│   │   ├── models/
│   │   │   ├── case.py                  # Case schema (FR-1, FR-2)
│   │   │   ├── diagnosis.py             # DiagnosisResult schema (FR-4, FR-5)
│   │   │   ├── routing.py               # RoutingDecision schema (FR-8, FR-9)
│   │   │   └── audit.py                 # AuditLogEntry schema (FR-26, section 7.2)
│   │   │
│   │   ├── data/
│   │   │   ├── synthetic_generator.py   # builds 50+ realistic cases (FR-3, section 7.3)
│   │   │   └── seed_data.json           # generated/saved batch for repeatable demo runs
│   │   │
│   │   ├── agents/
│   │   │   ├── detection.py             # FR-1, FR-2, FR-3
│   │   │   ├── diagnosis.py             # FR-4, FR-5, FR-6, FR-7
│   │   │   ├── routing.py               # FR-8, FR-9, FR-10
│   │   │   ├── voice_agent.py           # FR-13–FR-18 (mocked initially)
│   │   │   ├── execution.py             # FR-19, FR-20
│   │   │   └── guardrails.py            # FR-21–FR-25
│   │   │
│   │   ├── services/
│   │   │   ├── razorpay_client.py       # test-mode API wrapper (retry, payment link, mandate)
│   │   │   ├── llm_client.py            # Groq wrapper behind swappable interface (FR-18/NFR-8)
│   │   │   └── telephony_client.py      # mock now; Twilio implementation added later, same interface
│   │   │
│   │   ├── api/
│   │   │   └── routes.py                # /run-batch, /cases, /cases/{id}, /report
│   │   │
│   │   ├── audit/
│   │   │   ├── logger.py                # writes every decision/action (FR-26, NFR-5)
│   │   │   └── storage.py               # SQLite (simplest durable store for the demo)
│   │   │
│   │   └── reporting/
│   │       └── batch_report.py          # FR-28: recovery rate, breakdowns, exceptions
│   │
│   ├── tests/
│   │   ├── test_diagnosis.py
│   │   ├── test_routing.py
│   │   └── test_guardrails.py
│   │
│   ├── requirements.txt
│   ├── .env.example                     # RAZORPAY_KEY, GROQ_API_KEY, etc. (NFR-7)
│   └── run.py                           # local dev launcher
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── BatchSummary.jsx         # FR-28 summary cards
│   │   │   ├── CaseList.jsx             # FR-29 case list w/ status
│   │   │   ├── CaseDetail.jsx           # diagnosis + routing + outcome per case
│   │   │   └── TranscriptViewer.jsx     # FR-27 voice transcript display
│   │   ├── pages/
│   │   │   └── Dashboard.jsx
│   │   ├── api/
│   │   │   └── client.js                # calls backend REST endpoints
│   │   └── App.jsx
│   ├── package.json
│   └── public/
│
├── docs/
│   ├── PRD.md
│   ├── SRS.md
│   └── architecture-diagram.png         # add once structure is stable
│
├── README.md                            # setup + run instructions (submission requirement)
└── .gitignore
```

Design note on services/: every external dependency (Razorpay, LLM, telephony) sits behind its own client module with a fixed interface. This is what makes FR-18/NFR-8 real — swapping Groq for a stronger model later, or the mock voice agent for real Twilio, means changing the inside of one file, not the rest of the system.

## 2. Day-by-Day Implementation Plan

### Day 1 — Foundation, Detection, Diagnosis, Guardrail skeleton
Goal by end of day: a batch of synthetic cases can be generated, ingested, and correctly diagnosed, with every decision logged.
- Scaffold backend/ — FastAPI app boots, .env loading, config.py with guardrail defaults (retry limit, amount threshold, cooldown window) as named constants, not magic numbers.
- Build models/ schemas for Case, DiagnosisResult, AuditLogEntry (Sections 7.1–7.2 of SRS).
- Build synthetic_generator.py — generate 50+ cases across all 5 failure types (soft decline, hard decline, abandonment, mandate failure, overdue receivable), realistic amount ranges, some with prior retry history to exercise guardrails later.
- Build agents/detection.py — ingest + normalize into the internal case schema (FR-1, FR-2).
- Build agents/diagnosis.py using llm_client.py (Groq) with structured/constrained output (FR-5) — must return one of the 5 fixed failure types plus reasoning, never free text.
- Build audit/logger.py + audit/storage.py (SQLite) — log every diagnosis with its reasoning immediately (NFR-5).
- **Checkpoint:** run detection → diagnosis → audit log for the full 50-case batch from the command line; every case has a correct, logged classification.

### Day 2 — Routing, Guardrails, Execution, Mock Voice Agent
Goal by end of day: every case gets routed, guardrails are enforced, and the full pipeline (including a mocked voice call) runs end-to-end with real Razorpay test-mode execution calls.
- Build agents/guardrails.py first, since routing depends on it: retry cap check, amount-threshold flag, cooldown check, dispute/decline halt (FR-21–FR-25). Write this as a set of pure functions each routing/execution decision must pass through.
- Build agents/routing.py — explicit threshold rules mapping diagnosis + guardrail checks → one of {auto-retry, text nudge, voice call} (FR-8, FR-9). Log the exact rule that fired (FR-10).
- Build services/razorpay_client.py — wrap the real test-mode endpoints (payment retry, payment link creation, mandate re-trigger). Even though case data is synthetic, execution actions should call real test-mode Razorpay endpoints where the case type allows it, so the demo shows real API interaction.
- Build agents/execution.py — only fires after consent captured OR case is within auto-retry bounds (FR-19); logs outcome (FR-20).
- Build agents/voice_agent.py mocked: simulate a call by generating a realistic Hinglish conversation transcript via the LLM (no real Twilio/audio yet) and a simulated consent outcome. Interface must match what real Twilio+STT+TTS will later plug into (FR-18).
- Wire the fallback rule: if a mocked call "fails to connect" (simulate this for some % of cases), auto-route to text nudge (FR-16).
- **Checkpoint:** run the full pipeline end-to-end on all 50 cases — detection → diagnosis → routing → guardrail-checked execution/voice → audit log. No case should fall through unresolved or bypass a guardrail.

### Day 3 — Reporting, Dashboard, End-to-End Polish
Goal by end of day: a working React dashboard shows the batch report and case-level drill-down; the whole thing is demoable start to finish.
- Build reporting/batch_report.py — computes total at risk, total recovered, recovery rate, breakdown by failure type and channel, escalation count, unresolved count (FR-28).
- Build api/routes.py — endpoints to trigger a batch run, list cases, get case detail (with transcript), and get the batch report.
- Scaffold frontend/ — React app, BatchSummary, CaseList, CaseDetail, TranscriptViewer components wired to the backend API.
- Run the full batch through the UI: confirm summary numbers match the audit log, confirm a case detail view shows diagnosis reasoning + routing rule + transcript + outcome.
- Write the README.md with setup/run instructions (submission requirement).
- **Checkpoint:** a stranger could clone the repo, follow the README, run the batch, and see the dashboard populate correctly. This is your buildathon-submittable state.

### Day 4–5 — Real-World Testing
Goal: stress-test with realistic, messy scenarios before deciding on extra features.
- Test edge cases deliberately: a case with 3+ prior failures (should hit retry cap), a high-amount case (should require human-review flag, not auto-execute), a customer-decline scenario mid-call (should halt immediately), a call that fails to connect (should fall back cleanly).
- Re-run the full batch multiple times — confirm the recovery rate is reported honestly, including failures, not just the best run.
- Check every audit log entry is actually explainable — if you can't answer "why did the system do this" from the log alone, that's a gap to fix now, not at the panel interview.
- Fix whatever breaks. This is explicitly what the buildathon panel asks about ("what broke and how you solved it") — document it as you go.
- Only after this passes cleanly: consider extra features — wiring real Twilio + STT + TTS in place of the mock, upgrading the LLM, adding more nuanced routing rules.

## 3. What NOT to build in the first 3 days (explicitly deferred)
- Real Twilio/STT/TTS integration — mocked first, per your decision
- Merchant onboarding or multi-merchant support
- Legal/collections escalation workflows
- Any language beyond Hinglish
- Docker/containerization
- Model upgrades beyond Groq — the interface must support it, but don't spend Day 1–3 time on it

This keeps the 3-day build focused entirely on getting one clean, honest, end-to-end pipeline working — which is exactly what "the bar" and the 2-day test window are designed to validate.

---
---

# VERSION 2.0 — Updated after Day-2 implementation

Locked decisions this plan is built on:
- Backend: Python only (FastAPI)
- Frontend: React, separate frontend/ folder, single repo
- Data: fully synthetic dataset for MVP
- Voice: pipeline built and tested fully; telephony (Twilio) wiring still pending
- Scope: all 5 failure types from day one
- LLM: Gemini for voice conversation, Groq for diagnosis — both behind swappable provider interfaces
- No Docker — plain local run (venv + npm)
- Timeline: Day 1–3 = full build, Day 4–5 = real-world testing, then extra features if time remains

## Status Summary
| Day | Status | Notes |
|---|---|---|
| Day 1 | ✅ Complete | Foundation, detection, diagnosis, guardrail config, audit logging skeleton |
| Day 2 | ✅ Complete (with explicit out-of-scope items below) | Voice pipeline evolved substantially beyond original plan — see Change Log |
| Day 3 | Not started | Reporting, dashboard, end-to-end polish — scope adjusted below for new Day-2 components |
| Day 4–5 | Not started | Real-world testing |

**Day-2 explicitly out of scope (do not claim as done):**
- Production telephony integration / automated outbound calling infrastructure (Twilio)
- Production WhatsApp/SMS delivery
- Production database migration
- Full merchant dashboard
- Production deployment
- Large-scale analytics
- Production-grade authentication/authorization
- Webhook-driven payment reconciliation
- Full human-agent escalation workflow (flag-for-review only, no live queue)

## 1. Project Structure (updated)
```
vasooli-ai/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── pipeline.py
│   │   │
│   │   ├── models/
│   │   │   ├── case.py
│   │   │   ├── diagnosis.py
│   │   │   ├── routing.py
│   │   │   ├── audit.py
│   │   │   ├── intent.py                # NEW — customer intent taxonomy (FR-30)
│   │   │   ├── conversation.py          # NEW — session, state, turn history (FR-36, FR-37)
│   │   │   └── recovery_context.py      # NEW — structured business context (FR-38)
│   │   │
│   │   ├── data/
│   │   │   ├── synthetic_generator.py
│   │   │   └── seed_data.json
│   │   │
│   │   ├── agents/
│   │   │   ├── detection.py
│   │   │   ├── diagnosis.py
│   │   │   ├── routing.py
│   │   │   ├── guardrails.py
│   │   │   ├── intent_classifier.py     # NEW — FR-30–FR-32
│   │   │   ├── action_policy.py         # NEW — deterministic intent→action mapping, FR-33–FR-35
│   │   │   ├── conversation_state.py    # NEW — state machine, FR-36
│   │   │   └── voice_action_executor.py # NEW — FR-19 (expanded), FR-40–FR-43
│   │   │
│   │   ├── services/
│   │   │   ├── razorpay_client.py       # expanded: payment-link create + retrieve + status
│   │   │   ├── llm_client.py            # diagnosis-path LLM (Groq)
│   │   │   ├── voice_llm/               # NEW — VoiceLLM interface + Gemini implementation (FR-39)
│   │   │   ├── stt/                     # NEW — STTProvider interface + Deepgram/Sarvam implementation
│   │   │   ├── tts/                     # NEW — TTSProvider interface + ElevenLabs/Sarvam implementation
│   │   │   └── provider_factory.py      # NEW — selects provider implementation from settings
│   │   │
│   │   ├── api/
│   │   │   └── routes.py
│   │   │
│   │   ├── audit/
│   │   │   ├── logger.py                # expanded: intent, confidence, agent_response fields
│   │   │   └── storage.py               # expanded schema, FR-44
│   │   │
│   │   └── reporting/
│   │       └── batch_report.py
│   │
│   ├── tests/                            # 117 tests passing as of Day 2
│   ├── requirements.txt
│   ├── .env.example
│   └── run.py
│
├── frontend/                             # Day 3
│   └── (unchanged structure from v1.0 plan)
│
├── docs/
│   ├── PRD.md        (v2.0)
│   ├── SRS.md         (v2.0)
│   └── architecture-diagram.png
│
├── README.md
└── .gitignore
```

## 2. Day-2 Change Log (what was actually built vs. original plan)
The original Day-2 plan called for a mocked voice agent with a simple STT → LLM → TTS loop and a simulated transcript. The implementation evolved substantially beyond that scope. This section is the authoritative record of what changed.

**New capabilities added beyond the original Day-2 plan:**
- Explicit customer-intent taxonomy (9 intents, FR-30)
- Deterministic action-policy layer, separate from the LLM (FR-33, FR-34)
- PAYMENT_ALREADY_MADE intent with mandatory verification (FR-41)
- Payment-status verification against real Razorpay data (FR-41, FR-42)
- Razorpay payment-link retrieval (fetch_payment_link), verified live
- Payment-status normalization (created→pending, cancelled/expired→failed, etc.)
- Payment-link ID persistence in Recovery Context (FR-38, FR-40)
- VoiceActionExecutor as a dedicated execution component (FR-19 expanded)
- Guardrails integrated directly into the voice action path, not just text/auto-retry (FR-23 expanded)
- Consent-aware execution: explicit direct requests execute without a separate consent flag (FR-35)
- Conversation state machine (FR-36)
- Conversation history retained per session (FR-37)
- Structured RecoveryContext (FR-38)
- Expanded AuditLogger capturing intent, confidence, and agent response (FR-44)
- SQLite audit persistence, verified with a real logged record
- Conversation-level (not just case-level) audit records
- External-provider failure isolation (Razorpay, STT, TTS) — FR-46
- Safe orchestration-failure handling, distinguishing customer-facing vs. developer-facing error detail — FR-47
- Development debug diagnostics preserved separately from customer-facing responses
- Real Razorpay integration validated (not mocks): payment-link creation, payment-link retrieval, real payment-status flow
- Full voice → action → verification → audit flow validated end-to-end, not just unit-tested in isolation

**Real-world validation evidence (Day 2):**
- Automated test suite: 117 tests passed
- Real Razorpay payment-link creation: verified
- Real Razorpay payment-link retrieval: verified
- Full voice payment-status flow (customer claims payment → system verifies → correct response spoken): verified, including a Hindi-language test case where the customer claimed payment was made, Razorpay returned pending, and the agent correctly told the customer the payment was still pending rather than falsely confirming it
- Audit persistence: verified with a real logged record (customer_intent: payment_already_made, routing_decision: check_payment_status, action_taken: check_payment_status, action_outcome: pending)
- Provider abstraction: implemented (STT/LLM/TTS each swappable via factory)
- Failure handling: verified against a real Gemini 429 RESOURCE_EXHAUSTED quota event — original behavior crashed with an unhandled AttributeError; fixed to degrade safely to orchestration_failed with a safe customer-facing message and preserved developer diagnostics

**The core architectural upgrade, in one line:** Before: AI talks to the customer. Now: AI understands the customer → determines a controlled action → validates that action with guardrails → executes it through a provider → verifies the result → communicates only the verified result → records the entire interaction.

## 3. Day-by-Day Plan (updated)

### Day 1 — ✅ Complete
Foundation, detection, diagnosis, guardrail skeleton, audit logging. (See v1.0 plan above — unchanged, no revisions needed.)

### Day 2 — ✅ Complete
Original scope (routing, guardrails, execution, mock voice agent) was not just met but substantially exceeded — see Section 2 above for the full delta. Voice is a real, tested, multi-stage pipeline with intent classification, deterministic policy, guardrail-gated execution, live Razorpay payment-link and status integration, conversation state/history, provider abstraction, and verified failure handling. Telephony (Twilio) remains the one deferred piece, by design, since the voice pipeline itself is fully functional and demoable independent of the phone line.

### Day 3 — Reporting, Dashboard, End-to-End Polish (scope adjusted)
Goal by end of day: a working React dashboard shows the batch report and case-level drill-down, including the new intent/action/verification detail per conversation turn.
- Build reporting/batch_report.py — computes total at risk, total recovered, recovery rate, breakdown by failure type and channel, escalation count, unresolved count.
- Build api/routes.py — endpoints to trigger a batch run, list cases, get case detail (with transcript and per-turn intent/action/outcome annotations), and get the batch report.
- Scaffold frontend/ — React app with BatchSummary, CaseList, CaseDetail, TranscriptViewer components. TranscriptViewer should now show, per turn: customer utterance, classified intent, confidence, action taken, and verified outcome — this is the clearest way to demonstrate the "never trust an unverified claim" behavior live to the panel.
- Run the full batch through the UI: confirm summary numbers match the audit log; confirm a case detail view shows diagnosis reasoning, routing rule, full transcript with intent/action annotations, and outcome.
- Write/update the README.md with setup/run instructions, including provider API keys now required (Gemini, Deepgram/Sarvam or equivalent, ElevenLabs/Sarvam, Groq, Razorpay).
- **Checkpoint:** a stranger could clone the repo, follow the README, run the batch, and see the dashboard populate correctly — including opening a case that shows the payment-verification behavior.

### Day 4–5 — Real-World Testing (scope adjusted)
Goal: stress-test with realistic, messy scenarios before deciding on extra features.
- Test edge cases deliberately: a case with 3+ prior failures (retry cap), a high-amount case (human-review flag), a customer-decline scenario mid-call (immediate halt), a call that fails to connect (fallback), and a customer falsely claiming payment (must be caught and correctly contradicted by the verified Razorpay status).
- Re-run the full batch multiple times — confirm the recovery rate is reported honestly, including failures.
- Check every audit log entry — including conversation-level entries — is genuinely explainable from the log alone.
- Deliberately re-trigger a provider failure (e.g. simulate a Gemini/STT/TTS error) to confirm the safe-degradation behavior still holds, since this was fixed once already during Day 2 and should not regress.
- Fix whatever breaks; document it — the Gemini 429 incident from Day 2 is a strong, concrete "what broke and how you solved it" story to have ready for the panel.
- Only after this passes cleanly: consider extra features — wiring real Twilio telephony, upgrading further, adding more nuanced routing rules.

## 4. What Remains Explicitly Deferred (unchanged philosophy, updated list)
- Real Twilio telephony wiring — the voice pipeline is complete and tested; only the live outbound call leg remains
- Merchant onboarding or multi-merchant support
- Legal/collections escalation workflows
- Any language beyond Hinglish
- Docker/containerization
- Further model upgrades beyond current Gemini/Deepgram/ElevenLabs/Groq set
- Live human-agent queue (current system flags for review only)

This keeps Day 3 focused on making the substantial Day-2 work visible and demoable, rather than adding further scope before the panel sees it.

---
---

# VERSION 3.0 — Updated after Day-3 scope extension

Locked decisions: Python/FastAPI backend, React frontend (separate frontend/ folder, single repo), fully synthetic data for the base batch with real Razorpay test-mode execution calls, voice pipeline fully real (Gemini/Deepgram/ElevenLabs) with Twilio telephony still deferred, all 5 failure types, no Docker.

## Status Summary
| Day | Status |
|---|---|
| Day 1 | ✅ Complete — detection, diagnosis, guardrail skeleton, audit logging |
| Day 2 | ✅ Complete — full voice conversation pipeline, intent classification, action policy, payment verification, provider abstraction (see v2.0 plan above for full change log) |
| Day 3 | 🔒 Scope frozen below — RecoveryOrchestrator, case lifecycle, reporting engine, REST API, React dashboard |

**Prerequisite fix identified in Day-2 code review** (must land as part of D3.1–D3.2, not skipped):
- Customer dispute/decline guardrail check was being called with default (always-false) values instead of the real conversation signal.
- Outreach-cooldown guardrail was implemented but never invoked anywhere in the codebase.
- Both are small, contained fixes and map directly onto RecoveryOrchestrator's guardrail-application step — see D3.2 below.

## 1. Project Structure — Day 3 additions
```
vasooli-ai/
├── backend/
│   ├── app/
│   │   ├── orchestration/                    # NEW, Day 3
│   │   │   ├── recovery_orchestrator.py       # FR-54, FR-55
│   │   │   ├── recovery_lifecycle.py          # FR-51, FR-52, FR-53 — state machine
│   │   │   └── recovery_result.py             # FR-56
│   │   │
│   │   ├── services/
│   │   │   ├── idempotency.py                 # NEW — FR-57, FR-58
│   │   │   └── (existing Day-2 services unchanged)
│   │   │
│   │   ├── reporting/
│   │   │   └── recovery_metrics.py             # NEW — FR-59, FR-60, FR-61 (replaces
│   │   │                                        # the earlier planned batch_report.py
│   │   │                                        # with real lifecycle-driven metrics)
│   │   │
│   │   ├── api/
│   │   │   └── routes/                         # NEW, Day 3 — FR-62
│   │   │       ├── recovery.py                 # POST /api/recovery/run
│   │   │       ├── summary.py                  # GET  /api/recovery/summary
│   │   │       ├── cases.py                    # GET  /api/cases, /api/cases/{id}
│   │   │       ├── conversation.py              # GET  /api/cases/{id}/conversation
│   │   │       ├── audit.py                     # GET  /api/cases/{id}/audit
│   │   │       └── timeline.py                  # GET  /api/cases/{id}/timeline
│   │   │
│   │   └── agents/guardrails.py                 # AMEND — wire real dispute/decline/
│   │                                             # cooldown signals (D3.2 prerequisite)
│   │
│   └── tests/
│       ├── test_recovery_lifecycle.py           # NEW
│       ├── test_recovery_orchestrator.py        # NEW
│       ├── test_idempotency.py                  # NEW
│       ├── test_recovery_metrics.py             # NEW
│       ├── test_api_routes.py                   # NEW
│       └── test_guardrail_dispute_cooldown.py   # NEW — closes the Day-2 gap
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Dashboard.jsx                    # FR-63
│   │   │   ├── CaseList.jsx                     # FR-64
│   │   │   ├── CaseDetail.jsx                   # FR-65
│   │   │   ├── Conversation.jsx                 # FR-66 — conversation intelligence view
│   │   │   ├── Timeline.jsx                     # FR-67 — Agent Decision Timeline
│   │   │   └── Metrics.jsx                      # FR-63 headline metrics
│   │   ├── api/client.js                        # consumes the FastAPI routes above
│   │   └── App.jsx
│   └── package.json
│
└── docs/
    ├── PRD.md    (v3.0)
    ├── SRS.md    (v3.0)
    └── architecture-diagram.png
```

> **Implementation status note (post-code-review, added after the frozen plan text):** actual implemented paths differ cosmetically from this planned structure — real routes are `app/api/routes.py` (single file, not a `routes/` package) exposing `/api/run`, `/api/metrics`, `/api/cases`, `/api/cases/{id}`, `/api/cases/{id}/conversation`, `/api/cases/{id}/audit`, `/api/cases/{id}/timeline`. Functionally equivalent to the FR-62 surface. `orchestration/recovery_orchestrator.py` and `orchestration/recovery_lifecycle.py` are confirmed implemented as planned. Voice pipeline files exist as standalone scripts (`run_voice_pipeline.py`, `run_conversation.py`, `run_payment_link_conversation.py`, `run_payment_status_conversation.py`, `run_voice_payment_status.py`) rather than being invoked through `RecoveryOrchestrator`/the API — this is the confirmed gap tracked in `Vasooli-AI-Status-and-Gaps.md`, Section 2.2.

## 2. Day-3 Implementation Sequence (frozen — this order is authoritative)

**D3.1 — Recovery Case Lifecycle**
Implement the lifecycle state enum and transition rules (FR-51–53). A case only reaches RECOVERED via a verified Razorpay paid status — never a customer claim alone. Checkpoint: state transition unit tests pass for every documented path, including the dispute/decline/escalation terminal states.

**D3.2 — RecoveryOrchestrator (includes the guardrail prerequisite fix)**
Build process_case(case) coordinating: load context → diagnosis → routing → guardrails (fix dispute/decline signal wiring and invoke cooldown here, per the SRS v3.0 FR-48–50 amendment) → execute permitted strategy → track outcome → update lifecycle state → audit. RecoveryOrchestrator invokes ConversationOrchestrator for voice cases; it does not reimplement conversation logic. Checkpoint: a dispute mid-conversation now visibly blocks all further automated actions on that case for the rest of the session — write test_guardrail_dispute_cooldown.py first and confirm it fails against the old code, then passes against the fix.

**D3.3 — Outcome + Idempotency**
Implement RecoveryResult (FR-56) and duplicate-action protection (FR-57–58): a repeated payment-link request reuses the existing link; repeated payment-status checks are side-effect-free. Checkpoint: sending the same recovery request twice produces one action, not two.

**D3.4 — Reporting Engine**
Compute real metrics from case/action/audit data (FR-59–61): total cases, at-risk amount, recovered amount, recovery rate (documented formula), breakdowns by failure type/channel/status, plus operational counts. Checkpoint: metrics computed from a known synthetic batch match a hand-calculated expected value.

**D3.5 — FastAPI APIs**
Expose the six endpoint groups (FR-62): run, summary, cases list/detail, conversation, audit, timeline. Checkpoint: every endpoint returns real data from a completed batch run, no mocked responses.

**D3.6 — React Dashboard (scaffold)**
Set up the frontend project and wire it to the live API.

**D3.7 — Case List**
FR-64: case ID, customer, amount, failure type, channel, status, action, outcome.

**D3.8 — Case Detail**
FR-65: diagnosis, routing, guardrails applied, conversation, actions, payment verification, final outcome.

**D3.9 — Conversation Intelligence View**
FR-66: per-turn intent, confidence, action, outcome — the component that visibly proves the system reasons and acts, not just talks.

**D3.10 — Agent Decision Timeline**
FR-67: the chronological step-by-step visual (detected → diagnosed → strategy selected → contacted → intent → action → guardrails → executed → verified → outcome). This is the single highest-value component for the buildathon demo — prioritize polish here over any other UI element if time runs short.

**D3.11 — Audit / Reporting Integration**
Confirm the dashboard's numbers and the audit log agree exactly — no drift between what's logged and what's displayed.

**D3.12 — End-to-End Integration Tests**
Run the full flow: failed payment → diagnosis → recovery decision → voice interaction → customer intent → action → Razorpay → verification → case outcome → audit → dashboard. Deliberately re-test the dispute-blocks-further-action scenario end-to-end through the UI, not just the unit test from D3.2.

**D3.13 — UI/UX Polish**
Time-boxed; only after D3.1–D3.12 are functionally solid.

**D3.14 — Buildathon Demo Validation**
Full dry run of the actual pitch: lead with the Agent Decision Timeline on a payment-verification case (customer claims payment, system shows PAYMENT_PENDING, not RECOVERED), then the dashboard summary, then (if time) the dispute-blocks-action case as the "what we specifically hardened" story.

## 3. Testing Strategy
As listed in SRS v3.0 Section 9 — every feature gets tests before moving to the next layer in the sequence above; the guardrail-gap tests (test_dispute_blocks_further_action, test_decline_blocks_further_action, test_cooldown_enforced) are written and required to fail-then-pass as part of D3.2, not deferred to D3.12.

## 4. Day-3 Acceptance Criteria
See SRS v3.0 Section 10 for the full backend/frontend/end-to-end checklist. Day 3 is not considered complete until the guardrail-wiring fix is closed and covered by tests — this is a hard gate on D3.2, not an optional cleanup item.

## 5. What Remains Explicitly Deferred (confirmed for Day 3)
Real Twilio telephony wiring, merchant onboarding/multi-merchant support, legal/collections escalation workflows, non-Hinglish languages, Docker, further model upgrades beyond the current Gemini/Deepgram/ElevenLabs/Groq set, a live human-agent queue — and, new for Day 3: LangChain, LangGraph, Kafka, Redis, microservices, Kubernetes, additional LLMs without concrete justification. After Day 3, remaining time goes to demo quality, production hardening, and channel expansion — not further core-architecture changes.

## 6. Change Log
- **v3.0:** Replaced the old Day-3 plan (reporting + dashboard + polish) with the frozen D3.1–D3.14 sequence; added RecoveryOrchestrator, case lifecycle, RecoveryResult, idempotency, reporting engine, REST API, and React dashboard components to the project structure; folded the Day-2 guardrail-wiring gap (dispute/decline signal, cooldown enforcement) in as a mandatory D3.2 prerequisite with dedicated tests, rather than an unresolved finding; added explicit Day-3 non-goals to prevent architecture bloat.
- **v2.0:** Marked Day 1 & Day 2 complete; documented the full Day-2 change log (intent classification, action policy, conversation state, payment verification, provider abstraction, failure handling — all substantially beyond original Day-2 scope); adjusted Day 3/4-5 plans to account for the expanded Day-2 surface.

---
---

# VERSION 4.0 — Two-branch routing, SMS integration, no-terminal E2E

Locked decisions this version adds: text-nudge retired as a channel; routing is silent-auto-retry vs. voice+SMS-for-link; SMS (Twilio) is a real integration, WhatsApp/email are documented-only; no waiting period before voice escalation; the product must be demoable end-to-end through the UI alone.

## Status Summary
| Item | Status |
|---|---|
| Two-branch routing | Decided, not yet built |
| Twilio SMS integration | Decided, not yet built — confirmed no existing SMS/Twilio code in the codebase |
| SMS-delivers-payment-link wiring | Decided, not yet built |
| Case-creation form + endpoint | Decided, not yet built |
| Conversation-turn API + UI (text-based) | Decided, not yet built — this is the single biggest blocker to a no-terminal demo |
| In-browser audio (stretch) | Not yet scoped in detail |
| Session-level dispute persistence fix (FR-49, carried from Day-3 gap report) | Still open, independent of this version |

## 1. Project Structure — Version 4 additions
```
vasooli-ai/
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   └── sms/                            # NEW
│   │   │       ├── sms_provider.py              # SMSProvider interface
│   │   │       └── twilio_sms.py                # Twilio implementation, FR-73
│   │   │
│   │   ├── agents/
│   │   │   ├── routing.py                       # AMEND — two-branch decision, FR-71/72
│   │   │   └── voice_action_executor.py         # AMEND — fire SMS on payment-link creation, FR-74
│   │   │
│   │   └── api/
│   │       └── routes.py                        # AMEND — add:
│   │                                             #   POST /api/cases              (FR-75, case creation)
│   │                                             #   POST /api/cases/{id}/conversation-turn  (FR-76)
│   │
│   └── tests/
│       ├── test_routing_two_branch.py            # NEW
│       ├── test_sms_provider.py                  # NEW
│       ├── test_sms_on_payment_link.py           # NEW
│       ├── test_case_creation_endpoint.py         # NEW
│       └── test_conversation_turn_endpoint.py     # NEW
│
├── frontend/
│   └── src/
│       └── components/
│           ├── CaseCreateForm.jsx                # NEW — FR-75, manual case input
│           └── ConversationChat.jsx              # NEW — FR-76, text-chat interface in CaseDetail
```

## 2. Version 4 Implementation Sequence

**D4.1 — Routing rewrite (two-branch)**
Rewrite `agents/routing.py` to resolve to `silent_auto_retry` or `voice_with_sms_link` (FR-71/72), replacing the three-branch decision. Confirm all of FR-21–25 guardrails still gate correctly regardless of which branch is chosen. Checkpoint: routing unit tests pass for both branches, including the boundary case (first-time soft decline vs. repeat soft decline).

**D4.2 — Twilio SMS provider**
Build `SMSProvider` interface and `TwilioSMS` implementation (FR-73), following the same factory pattern as STT/TTS/VoiceLLM. Checkpoint: a real test SMS is sent and received to a real number via Twilio's API.

**D4.3 — SMS-on-payment-link wiring**
In `voice_action_executor.py`, fire an SMS send immediately after a payment link is successfully created (FR-74). Checkpoint: creating a payment link during a conversation results in both a spoken response and a real SMS containing the link.

**D4.4 — Case-creation endpoint + form**
Add `POST /api/cases` (FR-75) that accepts manual case input and immediately runs it through `RecoveryOrchestrator.process_case()`. Build `CaseCreateForm.jsx` on the dashboard. Checkpoint: a case entered through the form appears in the case list and dashboard metrics without touching the batch generator. *Rationale for this feature existing at all: no live Razorpay production webhook feed is available in this build, so manual creation is how the full pipeline gets exercised with real cases — via the exact same `process_case()` path a webhook would use, not a simplified stand-in. Keep this in mind if webhook-driven intake is added later: manual creation should remain available alongside it, not be removed.*

**D4.5 — Conversation-turn endpoint**
Add `POST /api/cases/{id}/conversation-turn` (FR-76) wrapping `ConversationOrchestrator`/`VoicePipeline` for text input. This is the fix for the single largest gap identified in the Day-3 review — the voice pipeline currently has no route in front of it at all. Checkpoint: a full multi-turn conversation (including the payment-verification "customer claims paid, system checks Razorpay" behavior) can be conducted entirely through this endpoint with no CLI script involved.

**D4.6 — Conversation UI**
Build `ConversationChat.jsx` in the case detail view, wired to D4.5. Checkpoint: an operator can open a case in the dashboard and conduct the entire recovery conversation by typing, with the transcript, intent, action, and outcome all appearing live — matching what the existing Conversation/Timeline components already expect to display.

**D4.7 — Session-level dispute persistence fix (carried over, independent)**
Close the gap documented in the Day-3 Status & Gaps report (FR-49): a dispute earlier in a session must block all further automated actions for the rest of that session, not just the triggering turn. Write `test_dispute_blocks_further_action` first, confirm it fails against current code, then fix.

**D4.8 — (Stretch) In-browser audio**
Only after D4.1–D4.7 are solid: extend `ConversationChat.jsx` to record customer audio in-browser and play back real TTS audio, using the same D4.5 endpoint with an audio payload instead of text.

**D4.9 — No-terminal end-to-end validation**
Full dry run: create a case through the form (or select one from a batch run) → open its case detail → conduct the full recovery conversation through the chat UI → confirm a payment link is both spoken and delivered via real SMS → confirm the dashboard, timeline, and audit trail all reflect the real outcome — with zero terminal or CLI interaction at any point.

## 3. What's confirmed blocking a no-terminal E2E demo today (as of this version)
Direct code review confirms all of the following are currently **missing, not just disconnected**:
- No SMS/Twilio code exists anywhere in the codebase (confirmed via direct search of the backend).
- No route invokes the voice/conversation pipeline — it's CLI-script-only today.
- No case-creation endpoint exists.
- `routing.py` still implements the old three-branch logic.
- The SMS-on-payment-link behavior doesn't exist.

None of these are architecturally risky changes — each extends a pattern already proven elsewhere in the codebase (provider interfaces, REST endpoints, React components) — but all represent real, unbuilt work rather than wiring/configuration of something already built.

## 4. Change Log
- **v4.0:** Added the two-branch routing rewrite, Twilio SMS provider, SMS-on-payment-link wiring, case-creation endpoint/form, and conversation-turn endpoint/UI as the frozen D4.1–D4.9 sequence; carried the still-open session-level dispute persistence fix in as D4.7; enumerated exactly what in the current codebase blocks a genuinely terminal-free end-to-end demo.

---
---

# VERSION 5.0 — Restraint Ledger, Systemic Failure Circuit Breaker, Guardrail Backtest

Locked decisions this version adds: three USP features finalized after dedicated competitive research (see PRD v5.0 for full rationale and what was researched and rejected). All three build on existing infrastructure — the reporting engine, the guardrail layer, and the batch-run pipeline — rather than introducing new architecture.

## Status Summary
| Item | Status |
|---|---|
| Restraint Ledger | Finalized, not yet built — pure reporting-layer addition over existing audit data |
| Systemic Failure Circuit Breaker | Finalized, not yet built — new cohort-level guardrail, runs before existing per-case guardrails |
| Guardrail Backtest / Policy Impact Preview | Finalized, not yet built — new read-only simulation endpoint over existing batch data |

## 1. Project Structure — Version 5 additions
```
vasooli-ai/
├── backend/
│   ├── app/
│   │   ├── reporting/
│   │   │   └── restraint_ledger.py            # NEW — FR-79, FR-80
│   │   │
│   │   ├── agents/
│   │   │   └── circuit_breaker.py              # NEW — FR-82/83/84, cohort-level guardrail
│   │   │
│   │   ├── services/
│   │   │   └── guardrail_backtest.py           # NEW — FR-86/87/89, read-only simulation
│   │   │
│   │   └── api/
│   │       └── routes.py                       # AMEND — add:
│   │                                            #   GET  /api/reporting/restraint         (FR-79/80)
│   │                                            #   POST /api/guardrails/backtest          (FR-86/87)
│   │
│   └── tests/
│       ├── test_restraint_ledger.py             # NEW
│       ├── test_circuit_breaker.py               # NEW
│       └── test_guardrail_backtest.py            # NEW
│
├── frontend/
│   └── src/
│       └── components/
│           ├── RestraintMetric.jsx               # NEW — FR-80, headline dashboard metric
│           ├── CohortPauseBanner.jsx             # NEW — FR-85, systemic-pause visibility
│           └── GuardrailBacktestConsole.jsx       # NEW — FR-88, threshold-change preview UI
```

## 2. Version 5 Implementation Sequence

**D5.1 — Restraint Ledger**
Add `restraint_ledger.py` to the reporting engine: aggregate guardrail-block audit entries by reason (dispute, decline, threshold, cooldown) and sum their case amounts. Checkpoint: for a known synthetic batch, the restrained-amount total plus the recovered-amount total plus the still-unresolved amount reconciles exactly against the total at-risk amount — no case's amount is silently dropped or double-counted.

**D5.2 — Restraint metric on the dashboard**
Add `RestraintMetric.jsx` alongside the existing recovered-amount and recovery-rate cards on the main dashboard view (FR-80), with the same visual weight. Tag individual cases in the case list with their restraint reason where applicable (FR-81).

**D5.3 — Systemic Failure Circuit Breaker**
Add `circuit_breaker.py` as a new guardrail stage that runs once per batch/creation event, before any per-case guardrail. It groups the freshly-diagnosed cohort by failure signature (decline code, issuer, time window) and flags a spike per a configurable concentration threshold. Checkpoint: a synthetic batch deliberately seeded with a correlated-failure spike (e.g. 15 of 50 cases sharing the same decline code within a short window) results in that cohort being paused and flagged, while a normal batch with naturally distributed failure types proceeds through per-case guardrails as usual.

**D5.4 — Cohort-pause visibility**
Add `CohortPauseBanner.jsx` to the dashboard, distinctly styled from individual-case escalation (FR-70), so a paused cohort reads as "one systemic issue affecting many cases" rather than "many individual problems" (FR-85).

**D5.5 — Guardrail Backtest engine**
Add `guardrail_backtest.py`: given a completed batch's stored case data and a proposed (draft) guardrail/threshold configuration, replay each case's routing/guardrail decision under the draft configuration and diff it against the actual historical outcome. Strictly read-only — confirmed by test to never write to any live case, guardrail config, or audit record (FR-89). Checkpoint: backtesting an unchanged configuration against its own historical batch produces zero diffs, proving the simulation is faithful to the real decision logic it's replaying.

**D5.6 — Backtest console UI**
Add `GuardrailBacktestConsole.jsx`: a form for proposing a threshold change, a call to `POST /api/guardrails/backtest`, and a result view listing which historical cases would have flipped outcome (FR-88).

**D5.7 — Version 5 validation**
Confirm all three features against a shared synthetic batch: restraint and recovery figures reconcile to the total at-risk amount; a seeded correlated-failure spike triggers the circuit breaker and is visibly distinct in the dashboard from individual escalations; a backtested threshold change correctly identifies the specific cases that would flip, with zero side effects on live data.

**D5.8 — Audit trail hardening (tamper-evident chain + causal linkage)**
Add hash-chaining to `audit/logger.py`: each new entry includes a hash of the previous entry's content. Add a chain-verification utility that walks the log and confirms no entry was altered (FR-90/91). Separately, link (not just log adjacently) the detection → intervention → customer-action → verified-settlement sequence per recovered case, so the causal chain is directly queryable (FR-92). Checkpoint: deliberately altering a past audit entry in the database is detected by the verification check; a recovered case's full causal chain can be retrieved as one linked sequence, not reconstructed by hand from separate log rows.

## 3. Change Log
- **v5.0:** Added the Restraint Ledger, Systemic Failure Circuit Breaker, and Guardrail Backtest as the frozen D5.1–D5.7 sequence, all built as extensions of existing reporting/guardrail/batch infrastructure rather than new architecture. Added D5.8, hardening the existing audit trail with tamper-evident hash-chaining and explicit causal linkage, after further research rounds confirmed no additional standalone USP survived verification.

---
*(Next version appends below this line. Do not create a new file — this is the single master Implementation Plan.)*
