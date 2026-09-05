# Vasooli AI

**An autonomous, auditable revenue recovery agent for Razorpay merchants — voice-first, verification-first.**

Vasooli AI detects at-risk revenue (failed payments, abandoned checkouts, expired mandates, overdue receivables), diagnoses the specific reason it failed, and recovers it through a bounded, guardrail-gated action — including a real Hinglish voice conversation. Its one non-negotiable rule: **it never confirms a payment to a customer without independently verifying it against Razorpay first.**

---

## Table of Contents
1. [What Vasooli AI Does](#1-what-vasooli-ai-does)
2. [Key Features](#2-key-features)
3. [Architecture Overview](#3-architecture-overview)
4. [Why Cases Can Be Created Manually](#4-why-cases-can-be-created-manually)
5. [Prerequisites](#5-prerequisites)
6. [Backend Setup](#6-backend-setup)
7. [Frontend Setup](#7-frontend-setup)
8. [Running Tests](#8-running-tests)
9. [First Demo Walkthrough](#9-first-demo-walkthrough)
10. [Known Limitations & Roadmap](#10-known-limitations--roadmap)

---

## 1. What Vasooli AI Does

Most recovery tools treat every failed payment identically — the same template message, regardless of cause. Vasooli AI diagnoses the specific failure type, decides the correct bounded action for it, and — for cases that need a real conversation — talks to the customer directly, in Hinglish, through a full understand → decide → validate → execute → verify → respond → record loop. A separate, deterministic policy layer (not the LLM) decides what the system is allowed to do at every step, and no claim a customer makes is ever taken at face value: if they say they've already paid, the system checks Razorpay before saying anything back.

## 2. Key Features

- **Diagnosis & Routing** — LLM-based failure classification (constrained output, not free text), routed to a silent auto-retry or a full voice recovery conversation via a deterministic policy layer
- **Guardrails** — retry caps, high-value human-review thresholds, dispute/decline halts (persisted for the rest of a session, not just the triggering turn), and outreach cooldowns
- **Voice Recovery Conversation** — real STT → intent classification (9-intent taxonomy) → action policy → execution → Razorpay verification → TTS, reachable both via a browser-based chat interface and real Twilio telephony
- **SMS Payment-Link Delivery** — a payment link created mid-conversation is delivered by real SMS, not just spoken
- **Restraint Ledger** — reports, as a headline dashboard metric, how much revenue was deliberately *not* pursued and why (dispute, decline, threshold, cooldown) — not just what was recovered
- **Systemic Failure Circuit Breaker** — detects when many cases fail with the same signature in a short window and pauses outreach to the whole affected cohort, rather than confidently contacting each customer as if their failure were individual
- **Guardrail Backtest** — replay a past batch against a proposed guardrail/threshold change and see exactly which cases would flip outcome, before trusting the change live
- **Tamper-Evident Audit Trail** — every decision is logged in a hash-chained ledger, with the causal path (detection → intervention → customer action → verified settlement) explicitly linked, not just co-located in time

## 3. Architecture Overview

- **Frontend**: React (Vite) SPA — dashboard, case list, case detail (conversation, timeline, audit), manual case-creation form, guardrail backtest console
- **Backend**: Python, FastAPI — orchestration, guardrails, provider integrations, REST API
- **Database**: SQLite — the tamper-evident audit ledger
- **AI Provider Abstraction**: STT (Deepgram, Sarvam), TTS (ElevenLabs, Sarvam), LLMs (Groq, Gemini, OpenAI) — each behind an interchangeable provider interface, selected via factory, so no vendor is hardcoded into business logic
- **Orchestration**: `RecoveryOrchestrator` manages a case's full lifecycle (diagnosis → routing → guardrails → execution → verification); `ConversationOrchestrator` manages a single conversation turn within that lifecycle

## 4. Why Cases Can Be Created Manually

This is an intentional development-mode capability, not a placeholder. Live Razorpay production access (real merchant webhook events for failed payments) isn't available in this build, so manual case creation is how the full pipeline — diagnosis, routing, guardrails, voice conversation, payment verification, audit — gets exercised honestly, end to end, without fabricating data behind the scenes. It runs through the exact same `RecoveryOrchestrator.process_case()` path a webhook-triggered case would use — there is no separate "demo" code path. Once production webhook access exists, this doesn't go away: it remains useful for deliberately testing specific edge cases on demand, alongside webhook-driven detection as the primary intake path.

## 5. Prerequisites

- Python 3.13+
- Node.js 22+
- A Twilio account (voice/SMS)
- A Razorpay account (test mode)
- API keys for your chosen AI providers (Groq, Gemini, or OpenAI; Deepgram or Sarvam; ElevenLabs or Sarvam)

## 6. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then fill in your keys
uvicorn app.main:app --reload
```
Runs on `http://127.0.0.1:8000` by default.

## 7. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```
Runs on `http://localhost:5173` by default.

## 8. Running Tests

```bash
cd backend
python -m pytest
```
Note: a small number of provider-factory tests require real API keys to be present in `.env` to even instantiate (not just to make network calls) — this is expected, not a failure of the code itself.

## 9. First Demo Walkthrough

1. Start the backend and frontend (Sections 6–7).
2. Open `http://localhost:5173`.
3. Trigger a batch run from the dashboard, or add a single case manually via the case-creation form.
4. Open a case's detail view — check the Conversation, Timeline, and Audit tabs.
5. Send a message through the conversation interface (e.g. "I already paid") and watch the system verify against Razorpay before responding — it will not simply agree with the claim.
6. Check the Restraint Ledger and, if a correlated-failure batch was seeded, the Circuit Breaker pause banner.

## 10. Known Limitations & Roadmap

- **Twilio webhook signature validation** is not implemented on `/api/twilio/voice` / `/api/twilio/recording` in this build — acceptable for a temporary tunnel URL in a demo environment, but required before any production deployment.
- **WhatsApp and email** are planned recovery channels, designed to sit behind the same provider-interface pattern already used for SMS/STT/TTS — not built in this phase.
- **Production (live-mode) Razorpay integration** is out of scope for this build, which uses test-mode by design.
- **No authentication/authorization layer** exists — an explicit, documented non-goal for this phase, not an oversight.