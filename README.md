# 🎙️ Vaani.Fi — Voice-Powered MSME Credit Underwriting Agent

> Apply for a business loan just by **speaking, in your own language**. No forms, no branch visit, decision in under 5 minutes.
>
> Built on **Google Gemini** · LangGraph · FastAPI · RBI Account Aggregator

**Team ASH** · Build with Google Gemini Hackathon (YourStory × Google Cloud × Hack2skill)

- 🔗 **Live interactive demo:** https://claude.ai/artifact/HJseP3dLJUTYyS6tfYx3Mg
- 🎬 **Demo video:** _(add link)_
- 💻 **This repo:** full backend (Gemini + LangGraph) + frontend

---

## The problem

India has **63 million MSMEs** facing a **₹20 trillion** credit gap. Formal loan applications demand literacy, documents and branch visits — excluding the vernacular-first, digitally-underserved majority of small business owners. There is no voice-native, multilingual, end-to-end underwriting journey.

## The solution

Vaani.Fi is a **voice agent** that runs the entire underwriting journey as a conversation:

```
Borrower speaks (any Indian language)
        │
   Gemini Live  ── real-time multilingual understanding
        │
   LangGraph 5-node agent ── Greeting → KYC → Loan Intent → Data Fetch → Decision
        │
   Consent-gated data pull ── GSTN returns + bank cash-flow via RBI Account Aggregator
        │
   Gemini credit assessment ── score → approve / decline
        │
   Decision delivered by voice + WhatsApp (in the borrower's language)
```

Every lender session is written to a Loan Origination System (Supabase) and surfaced on a React dashboard for a loan officer.

---

## How this addresses the judges' feedback

| Judge note | Where it's answered |
|---|---|
| **Consent-gated OTP / AA authorization without voice-security risks** | `backend/services/consent.py` — AA consent artifact + OTP verified **on-screen, never spoken aloud**. See `docs/architecture.md#consent--security`. |
| **Noisy-environment multilingual performance** | `backend/agent/gemini_client.py` uses Gemini's native audio understanding; demo video shows Hindi/Tamil/English with background noise. See `docs/architecture.md#multilingual--noise`. |
| **Granular per-loan unit-cost breakdown** | `docs/cost_model.md` + the live cost meter in the frontend. ≈ **₹19.03 / loan** vs ₹400–1,500 manual. |

---

## Architecture

```
┌──────────────┐   voice    ┌───────────────────────────────┐
│  Borrower    │◀──────────▶│  FastAPI (main.py) │
│  (phone/web) │   audio    └───────────────┬───────────────┘
└──────────────┘                            │
                                 ┌───────────▼───────────┐
                                 │  LangGraph agent       │
                                 │  (agent/graph.py)      │
                                 │  5-node state machine  │
                                 └───────────┬───────────┘
            ┌────────────────────────────────┼────────────────────────────────┐
            ▼                                 ▼                                 ▼
 ┌──────────────────┐            ┌──────────────────────┐          ┌────────────────────┐
 │ Gemini client    │            │ Data services        │          │ Notification       │
 │ (gemini_client)  │            │ consent / AA / GSTN  │          │ whatsapp.py        │
 │ STT + LLM + TTS  │            │ scoring.py           │          └────────────────────┘
 └──────────────────┘            └──────────────────────┘
```

> **Note on the data integrations:** Sahamati Account Aggregator (FIU onboarding) and the GSTN GSP API require multi-week regulated onboarding. The client classes in `backend/services/` implement the **real request/response shapes and auth flow**, and fall back to clearly-labelled **sandbox data** (`backend/data/sandbox.py`) until live credentials are supplied via `.env`. Flip `USE_SANDBOX=false` once onboarded — no other code changes.

---

## Tech stack

| Layer | Technology |
|---|---|
| Voice AI | **Google Gemini** (`gemini-3.8-flash`, native audio understanding) |
| Agent orchestration | **LangGraph** (5-node state machine) |
| Backend | **FastAPI** + **uvicorn** (async) |
| Bank data | **Sahamati Account Aggregator** (RBI-regulated) |
| GST data | **GSTN** sandbox API (via GSP) |
| LOS / DB | **Supabase** (Postgres) |
| Notifications | **Meta WhatsApp Business API** |
| Deploy | **Google Cloud Run** (serverless) |
| Lender dashboard | React + Tailwind |

---

## Quickstart

```bash
# 1. Clone & enter
git clone <your-repo-url> && cd Vaani.Fi

# 2. Create a virtualenv and install
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Configure — get a free Gemini key at https://aistudio.google.com/apikey
cp .env.example .env
#   then edit .env and paste your GEMINI_API_KEY

# 4. Run the backend
uvicorn backend.main:app --reload --port 8000
#   open http://localhost:8000/docs  (interactive API)
#   open frontend/index.html         (the voice UI)
```

With `USE_SANDBOX=true` (the default) the app runs **end-to-end with no external accounts** except the Gemini key — ideal for the demo. The AA/GSTN/WhatsApp/Supabase keys are optional and only needed to go live.

---

## Deploy to Google Cloud Run

The API and the voice UI ship as one container (UI at `/`, API docs at `/docs`). With the `gcloud` CLI authenticated to your project:

```bash
gcloud run deploy vaani-fi \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --set-env-vars "USE_SANDBOX=true,GEMINI_MODEL=gemini-3.8-flash,GEMINI_API_KEY=YOUR_KEY"
```

Cloud Run builds the `Dockerfile`, deploys, and returns a public HTTPS URL — that URL is the live, Gemini-powered prototype. (Prefer Secret Manager or the Cloud Run console for the key in production rather than `--set-env-vars`.)

## Project layout

```
Vaani.Fi/
├── backend/
│   ├── main.py                     FastAPI app + routes
│   ├── config.py                   env config
│   ├── agent/
│   │   ├── state.py                LangGraph state schema
│   │   ├── nodes.py                the 5 node functions
│   │   ├── graph.py                graph wiring
│   │   └── gemini_client.py        Gemini STT + LLM + TTS wrapper
│   ├── services/
│   │   ├── consent.py              AA consent artifact + OTP (secure)
│   │   ├── account_aggregator.py   Sahamati AA client (+ sandbox)
│   │   ├── gstn.py                 GSTN returns client (+ sandbox)
│   │   ├── scoring.py              credit scoring
│   │   └── whatsapp.py             decision notification
│   └── data/sandbox.py             labelled sandbox borrower data
├── frontend/index.html             the voice web app
├── docs/
│   ├── architecture.md
│   └── cost_model.md
├── demo/demo_script.md             90-second demo video script
├── requirements.txt
├── .env.example
└── .gitignore
```

## License

MIT — built for the Build with Google Gemini Hackathon, 2026.
