# Vasooli AI — Current Build Spec (Effective State, All Versions Resolved)

**Purpose of this document:** the PRD/SRS/Implementation Plan are now at v5, each with a full version history. This document is NOT a new version of any of them — it is a single, current-state reference that resolves all five versions into exactly what is true *right now*, in the exact order to build it, so nothing superseded (e.g. the retired three-branch routing, the retired text-nudge channel) gets built by mistake. When in doubt about "why," the three master docs have the full reasoning; this document exists so you don't need to read them while actually building.

**How to use this:** work top to bottom. Each item states what to build, the exact logic/fields/endpoints involved, what it supersedes (if anything), and a checkpoint to confirm it's actually done before moving to the next item.

---

## SECTION 0 — What already exists and is verified working (do not rebuild)

Confirmed via direct code review and a passing test suite (165/165 at last check) — do not re-implement these:
- Detection, diagnosis (constrained LLM output, 5 failure types), urgency/value scoring
- Intent classification (9-intent fixed taxonomy), deterministic action policy (LLM never executes directly)
- Payment-link creation and payment-status verification against real Razorpay test-mode data
- Payment-status normalization (created→pending, cancelled/expired→failed, paid, not_found)
- Retry-limit guardrail, high-value human-review threshold guardrail, per-turn dispute/decline guardrail, cooldown guardrail
- Recovery case lifecycle state machine, RecoveryOrchestrator (planning + execution split), RecoveryResult
- Idempotent payment-link reuse, idempotent payment-status checks
- Reporting engine (recovery rate, breakdowns), REST API (`/api/run`, `/api/metrics`, `/api/cases`, `/api/cases/{id}`, `/api/cases/{id}/conversation`, `/api/cases/{id}/audit`, `/api/cases/{id}/timeline`)
- React dashboard: Dashboard, CaseList, CaseDetail (wired to Conversation, Timeline, Audit components — confirmed not orphaned)
- Provider abstraction (STT/TTS/VoiceLLM behind factories), external-provider failure isolation, audit-logging failure isolation

---

## SECTION 1 — Fix before anything else (correctness bugs in already-built code)

### 1.1 Session-level dispute/decline persistence — HIGHEST PRIORITY
**The bug:** the guardrail correctly blocks the *turn* a customer disputes or declines, but has no memory across turns. A dispute in turn N followed by "send me the link" in turn N+1 currently still creates a link.
**The fix:** in `process_message()` (`conversation_orchestrator.py`), before calling `check_customer_intent()`, add: if `session.state in (ConversationState.DISPUTED, ConversationState.DECLINED)`, short-circuit to blocked — same guardrail shape as the existing per-turn fix, applied at session scope instead.
**Test to write first (must fail against old code, pass against the fix):** `test_dispute_blocks_subsequent_turn_action` — dispute on turn 1, request a payment link on turn 2, assert no link is created.
**Why first:** this is a "stopping rules" gap, and stopping rules are explicitly named in the AI Revenue Recovery track's evaluation bar. Everything else in this document is additive; this is a correction to something already claimed as done.

---

## SECTION 2 — Routing model (supersedes the original three-branch design)

**Supersedes:** the original routing decision of `{auto-retry, text-nudge, voice call}` (SRS v1.0 FR-8, Implementation Plan v1.0). Text-nudge as a standalone channel no longer exists. Do not build a text-nudge channel.

**Current model — exactly two branches:**
1. `silent_auto_retry` — no customer contact at all. Applies only when: failure type is `soft_decline` AND `retry_count == 0` (i.e. this is the case's first attempt).
2. `voice_with_sms_link` — voice conversation, with SMS used *solely* to deliver a payment link created during that conversation (never as an independent nudge message). Applies to every other case: hard declines, checkout abandonment, mandate failures, overdue receivables, and any soft decline that already failed a silent retry.

**Unchanged, regardless of branch:** retry-attempt cap, high-value human-review threshold, dispute/decline halt (see Section 1.1 fix), cooldown. None of these are affected by which branch a case takes.

**Build location:** rewrite `agents/routing.py`.
**Checkpoint:** unit tests confirm both branches resolve correctly, including the exact boundary case — a soft decline with `retry_count == 1` must resolve to `voice_with_sms_link`, not `silent_auto_retry`.

---

## SECTION 3 — SMS integration (new, real, from scratch)

**Confirmed via direct code search: no SMS or Twilio code exists anywhere in the current codebase. This is a clean build, not a wiring task.**

**3.1 Provider:** build `services/sms/sms_provider.py` (interface) and `services/sms/twilio_sms.py` (implementation) — same factory pattern as `STTProvider`/`TTSProvider`/`VoiceLLM`.

**3.2 Trigger condition:** when `voice_action_executor.py` successfully executes `create_payment_link` during a conversation, immediately send that same link via SMS to the customer's registered number, in addition to speaking it. This is the *only* trigger for SMS — it is never sent as an independent outreach message, and it is never sent for `silent_auto_retry` cases.

**3.3 Scope boundary — do not build:** WhatsApp integration, email integration. These are documented in the PRD as planned expansions on the same provider-interface pattern, not built in this phase.

**Checkpoint:** a payment link created during a live conversation results in both a spoken response and a real, received SMS containing the link, verified against a real Twilio test send.

---

## SECTION 4 — No-terminal end-to-end operability

**4.1 Case-creation endpoint + form**
- New endpoint: `POST /api/cases` — accepts manually entered case data, immediately runs it through `RecoveryOrchestrator.process_case()`.
- New UI component: `CaseCreateForm.jsx` on the dashboard.
- This supplements the existing batch-run endpoint — do not replace it. Both remain available.
- **Checkpoint:** a case entered through the form appears in the case list and in dashboard metrics without touching the synthetic batch generator.

**4.2 Conversation-turn endpoint + UI — this is the single largest existing gap**
- Confirmed via direct code review: the voice pipeline (`ConversationOrchestrator`/`VoicePipeline`) is currently reachable *only* via standalone CLI scripts (`run_voice_pipeline.py` and similar) — no API route invokes it at all.
- New endpoint: `POST /api/cases/{id}/conversation-turn` — wraps `ConversationOrchestrator` for text input (operator types what the customer says; the endpoint runs the real intent → policy → guardrail → execution → verified-response pipeline and returns the result).
- New UI component: `ConversationChat.jsx` in the case detail view.
- Audio input/output (record customer speech, play back TTS) is an optional stretch addition once the text version works — not required to satisfy this requirement.
- **Checkpoint:** a full multi-turn conversation, including the payment-verification "customer claims paid, system checks Razorpay" behavior, can be conducted entirely through this endpoint/UI, with zero CLI or terminal interaction.

**4.3 SMS auto-fires as part of the existing execution flow** — no separate manual trigger step; this is already covered by Section 3.2 above, listed here only to confirm it requires no additional "start SMS" action from the operator.

---

## SECTION 5 — The three finalized USP features (v5)

Build these only after Sections 1–4 are functionally solid — they are additive differentiators, not core functionality, and a working core with zero USPs beats a broken core with three.

### 5.1 Restraint Ledger
- **What:** a headline dashboard metric — total amount where an automated action was available but not taken, broken down by reason (dispute halt, decline halt, high-value threshold, cooldown block).
- **Data source:** no new capture needed — every guardrail block already writes an audit entry with a reason and case amount. This is a new aggregation view only.
- **Build:** `reporting/restraint_ledger.py` (aggregation), `RestraintMetric.jsx` (dashboard card, same visual weight as recovered-amount/recovery-rate), case-list tagging of restraint reason.
- **New endpoint:** `GET /api/reporting/restraint`.
- **Checkpoint:** for any given batch, restrained-amount + recovered-amount + still-unresolved-amount reconciles exactly to the total at-risk amount — no case's amount silently dropped or double-counted.

### 5.2 Systemic Failure Circuit Breaker
- **What:** a population-level guardrail, separate from and evaluated before all per-case guardrails. Scans a freshly-diagnosed cohort (batch run or new case) for a correlated-failure-signature spike — an unusual concentration of cases sharing the same decline code, issuer, or failure signature within a short time window. If found, pauses all customer-facing outreach for the entire affected cohort and flags it for human review as a probable systemic issue, rather than contacting each customer individually.
- **Real-world grounding:** NPCI (India's UPI infrastructure body) has publicly acknowledged transactions being declined due to intermittent technical issues on their own systems, affecting many customers simultaneously — this is a documented real pattern, not a hypothetical.
- **Build:** `agents/circuit_breaker.py`, run once per batch/creation event before per-case guardrails.
- **UI:** `CohortPauseBanner.jsx`, visually distinct from individual-case escalation.
- **Checkpoint:** a synthetic batch deliberately seeded with a correlated spike (e.g. 15 of 50 cases sharing one decline code in a tight window) results in that cohort being paused and flagged; a normal batch with naturally distributed failures proceeds through per-case guardrails as usual, unaffected.

### 5.3 Guardrail Backtest / Policy Impact Preview
- **What:** replay a completed batch's actual case data against a proposed (not-yet-live) guardrail/threshold configuration, showing exactly which historical cases would have changed outcome under the new rule — without applying the new rule to any real case.
- **Honest framing for the submission:** the general backtesting-before-deploy technique is proven in an adjacent fintech category (card-authorization rule backtesting), not previously found applied to revenue-recovery guardrails specifically — frame it that way, not as "zero prior art anywhere."
- **Build:** `services/guardrail_backtest.py` (strictly read-only — must never write to any live case, config, or audit record), `GuardrailBacktestConsole.jsx`.
- **New endpoint:** `POST /api/guardrails/backtest`.
- **Checkpoint:** backtesting an *unchanged* configuration against its own historical batch produces zero diffs (proves the simulation faithfully replays real decision logic); running a backtest never modifies live data, verified by test.

### 5.4 Audit trail hardening (not a headline USP — pitch as a strengthening of existing audit)
- **What:** (a) hash-chain each audit entry to the previous one, so tampering with a past entry is detectable; (b) explicitly link the causal chain per recovered case — detection → intervention → customer action → verified settlement — as one queryable sequence, not separately-timestamped rows an auditor has to infer a story from.
- **Build:** amend `audit/logger.py` for hash-chaining, add a chain-verification utility, add causal-chain linkage to the recovery-result data model.
- **Checkpoint:** deliberately altering a past audit entry in the database is detected by the verification check; a recovered case's full causal chain retrieves as one linked sequence.

---

## SECTION 6 — Recommended priority if time runs out

1. Section 1.1 (dispute persistence fix) — smallest, and a direct correctness gap in something already claimed done
2. Section 2 (routing rewrite) — required foundation for everything else in Sections 3–4
3. Section 4.2 (conversation-turn endpoint) — the single highest-impact fix for demoability; without it, the panel cannot see your best-built feature (voice) working live
4. Section 3 (SMS) — needed for Section 4.2's full value (spoken link → also delivered link)
5. Section 4.1 (case-creation form) — nice-to-have alongside the batch demo, not required for it
6. Section 5.1 (Restraint Ledger) — cheapest, safest of the three USPs; build this one if only one USP fits
7. Section 5.2 (Circuit Breaker) — second USP if two fit
8. Section 5.4 (audit hardening) and Section 5.3 (Backtest) — last priority; valuable but not required for a coherent, demoable, differentiated submission

---

## SECTION 7 — Full test checklist (one line per checkpoint above, for a final pre-submission pass)

- [ ] `test_dispute_blocks_subsequent_turn_action` — fails on old code, passes on fix
- [ ] Routing: soft decline + retry_count=0 → silent_auto_retry; soft decline + retry_count=1 → voice_with_sms_link
- [ ] Real Twilio SMS received containing a real payment link, triggered only by link creation during a conversation
- [ ] Case created via `POST /api/cases` appears in case list and dashboard metrics
- [ ] Full multi-turn conversation, including payment-verification behavior, conducted entirely via `POST /api/cases/{id}/conversation-turn` — zero terminal use
- [ ] Restraint + recovered + unresolved amounts reconcile exactly to total at-risk, for a known batch
- [ ] Seeded correlated-failure batch triggers the circuit breaker; normal batch does not
- [ ] Backtesting an unchanged config produces zero diffs; backtest never writes to live data
- [ ] Altering a past audit entry is detected by chain verification; a recovered case's causal chain retrieves as one linked sequence
