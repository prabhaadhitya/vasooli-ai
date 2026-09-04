# Vasooli AI

Vasooli AI is an AI-powered revenue recovery (debt collection) system designed to automate outreach, negotiation, and settlement verification for pending payments. It uses intelligent orchestration to diagnose payment failures, route cases based on business rules and guardrails, and execute recovery actions via voice and SMS.

## 1. Project Overview

### What Vasooli AI does
Vasooli AI manages the entire lifecycle of a payment recovery case. Instead of relying purely on human agents, it uses a multi-modal AI orchestrator to contact customers, understand their intent (e.g., promises to pay, disputes, requests for more time), and automatically take appropriate action, such as generating and sending a Razorpay payment link.

### Core Revenue Recovery Workflow
1. **Diagnosis**: The system analyzes the case to determine why the payment failed.
2. **Routing**: Based on the diagnosis and guardrails (e.g., high-value thresholds, cooldowns), the system routes the case to an automated action or escalates to human review.
3. **Execution & Orchestration**: For automated outreach, the system handles the conversation via Twilio Voice, leveraging STT and TTS to converse naturally. 
4. **Settlement**: Upon successful negotiation, the system generates a Razorpay payment link, sends it via SMS, and tracks the payment status to mark the case as recovered.

## 2. Architecture Overview

* **Frontend**: React Single-Page Application (SPA) built with Vite and TailwindCSS, providing a dashboard to view cases, audit logs, causal chains, and batch reports.
* **Backend**: Python-based FastAPI application handling orchestration, AI interactions, and external integrations.
* **Database**: SQLite handles relational data like the tamper-evident audit ledger (`audit.db`).
* **AI/Provider Abstraction**: A flexible provider factory supporting STT (Deepgram, Sarvam), TTS (ElevenLabs, Sarvam), and LLMs (Groq, OpenAI, Gemini) to avoid vendor lock-in.
* **Recovery/Orchestration Flow**: Divided into a `RecoveryOrchestrator` (managing the overall lifecycle and safety circuit breakers) and a `ConversationOrchestrator` (managing turn-by-turn voice interactions).

## 3. Prerequisites

Ensure you have the following installed before proceeding:
* **Python**: v3.13.1
* **Node.js**: v22.16.0
* Twilio Account (for voice/SMS capabilities)
* Razorpay Account (Test mode for generating payment links)
* API Keys for your preferred AI providers (e.g., Groq, OpenAI, Gemini, Deepgram, ElevenLabs, Sarvam)

## 4. Backend Setup

1. Open your terminal and navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up the environment configuration:
   ```bash
   cp .env.example .env
   ```
5. Open `.env` and fill in the required configuration keys (Twilio, Razorpay, Groq, etc.).
6. Start the backend development server:
   ```bash
   uvicorn app.main:app --reload
   ```
   *The backend runs on `http://127.0.0.1:8000` by default.*

## 5. Frontend Setup

1. Open a new terminal window and navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install the Node.js dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
   *The frontend runs on `http://localhost:5173` by default.*

## 6. Testing

The backend includes a comprehensive test suite to validate business logic, orchestrator behavior, and the tamper-evident audit ledger.

To run the backend tests:
```bash
cd backend
python -m pytest
```

## 7. First Demo

To run your first end-to-end demo of the system:
1. **Start Backend**: Run `uvicorn app.main:app --reload` in the `backend/` directory.
2. **Start Frontend**: Run `npm run dev` in the `frontend/` directory.
3. **Open Dashboard**: Navigate to `http://localhost:5173` in your browser.
4. **Trigger Cases**: Use the frontend interface (or `/api/run` if testing a batch) to load recovery cases.
5. **Open a Case**: Click into a specific case to view its details and audit timeline.
6. **Send a Conversation Message**: Use the provided chat interface in the case view to simulate a customer response (e.g., "I will pay tomorrow") and observe the AI orchestrator's automated routing and SMS generation.

## 8. Important Environment Limitation (Twilio Webhooks)

**Note on Security**: The current development implementation of the Twilio webhook endpoints (`/api/twilio/voice` and `/api/twilio/recording`) does not perform Twilio signature validation using `RequestValidator`. The webhooks are currently unprotected and assume incoming requests are legitimately originating from Twilio. 

**This simplification must be secured with proper cryptographic signature validation before deploying to a production environment.**
