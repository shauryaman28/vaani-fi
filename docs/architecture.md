# Vaani.Fi — Architecture

## Overview

Vaani.Fi runs an entire MSME loan underwriting journey as a **voice conversation**.
The borrower speaks in their own language; a LangGraph agent, powered by Google
Gemini, collects KYC and loan intent, obtains consent, pulls GST + bank data,
scores the applicant, and returns a decision — by voice and WhatsApp — in under
five minutes.

## The 5-node LangGraph agent (`backend/agent/graph.py`)

| # | Node | Responsibility | Gemini used for |
|---|------|----------------|-----------------|
| 1 | **Greeting** | Detect language, greet, capture name | name extraction |
| 2 | **KYC** | Capture business type / PAN verbally | slot parsing |
| 3 | **Loan Intent** | Capture amount, purpose, tenure | free-form → structured slots |
| 4 | **Data Fetch** | *After consent+OTP*, pull GSTN + AA data | — |
| 5 | **Decision** | Score → approve/decline, narrate | borrower-friendly rationale in-language |

Conditional edges let the agent remain on a stage until it has what it needs
(e.g. re-ask for a missing slot), then advance — exactly like a real conversation.

## Consent & security

> Addresses the judges' note on *consent-gated OTP/AA authorization without
> violating voice-security best practices.*

1. **No data before consent.** The Data Fetch node refuses to run until a consent
   artifact is approved. The agent only *navigates* the borrower to the consent
   screen; it does not collect authorization by voice.
2. **Itemised consent artifact** (`services/consent.py → build_consent_artifact`)
   mirrors the RBI Account Aggregator model: FIU, FIP, data types, purpose,
   consent mode (`VIEW`), frequency (`ONETIME`), validity, data-life, consent-id.
3. **OTP is screen-only.** The one-time password is entered on the app/web UI and
   verified server-side (`/consent/verify`). It is **never requested, read back,
   or accepted over the voice channel** — closing the vishing/voice-replay risk.
4. **Least data, short life.** One-time VIEW consent, 24-hour validity, data
   deleted after the decision.

## Multilingual & noise

> Addresses the judges' note on *noisy-environment multilingual performance.*

- Gemini's native audio understanding (`agent/gemini_client.py → transcribe`)
  handles code-mixed Indian-language speech; the Live API streams audio
  bidirectionally in production.
- Five languages are wired today (Hindi, English, Tamil, Telugu, Marathi — see
  `config.SUPPORTED_LANGUAGES`); the UI and agent prompts switch per session.
- The demo video shows Hindi and Tamil sessions completing with background noise
  (market/traffic) to evidence real-world robustness.

## Data integrations

| Source | Framework | Status in this repo |
|--------|-----------|---------------------|
| Bank cash-flow | Sahamati **Account Aggregator** (RBI) | real flow shapes in `services/account_aggregator.py`; sandbox fallback |
| GST returns | **GSTN** via GSP | real shapes in `services/gstn.py`; sandbox fallback |
| Notifications | Meta **WhatsApp Business API** | `services/whatsapp.py`; logs in sandbox |
| LOS | **Supabase** | hook points in `main.py` session store |

Set `USE_SANDBOX=false` and supply credentials in `.env` to switch any
integration to live — no other code changes.

## Deployment

The backend is a stateless FastAPI app → containerise → **Google Cloud Run**
(serverless, scale-to-zero). The frontend is a static page served anywhere.
Session state moves to Supabase/Redis for horizontal scale.
