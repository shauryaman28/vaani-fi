"""
Vaani.Fi backend — FastAPI.

Exposes the voice underwriting agent as a turn-based conversational API plus the
secure consent/OTP endpoints. The formal agent is defined in agent/graph.py
(LangGraph 5-node machine); this API steps it one conversational turn at a time
and gates the data-fetch stage behind on-screen OTP verification.

Run:  uvicorn backend.main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from __future__ import annotations
import uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config
from .agent.state import AgentState
from .agent import nodes
from .services import consent as consent_svc

app = FastAPI(title="Vaani.Fi API", version="1.0.0",
              description="Voice-powered MSME credit underwriting agent, built on Google Gemini.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Serve the voice UI at the root, same-origin with the API (so the deployed
# Cloud Run URL is the complete, Gemini-powered prototype).
_FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "index.html"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(str(_FRONTEND))

# in-memory session store (swap for Supabase/Redis in prod)
SESSIONS: dict[str, AgentState] = {}

_NODE = {
    "greeting": nodes.greeting_node,
    "kyc": nodes.kyc_node,
    "intent": nodes.intent_node,
    "fetch": nodes.fetch_node,
    "decision": nodes.decision_node,
}


# ─── schemas ──────────────────────────────────────────────
class StartReq(BaseModel):
    language: str = "hi"
    mobile: str | None = None


class TurnReq(BaseModel):
    session_id: str
    text: str


class ConsentVerifyReq(BaseModel):
    session_id: str
    consent_id: str
    otp: str


# ─── health ───────────────────────────────────────────────
@app.get("/health")
def health():
    return {"ok": True, "gemini": config.gemini_ready(), "sandbox": config.USE_SANDBOX}


# ─── start a session ──────────────────────────────────────
@app.post("/session/start")
def start(req: StartReq):
    sid = uuid.uuid4().hex
    state: AgentState = {
        "stage": "greeting", "history": [], "cost_log": [],
        "borrower": {"language": req.language, "mobile": req.mobile or ""},
        "loan": {}, "data": {}, "consent_granted": False, "turn_input": "",
    }
    nodes.greeting_node(state)            # emit the opening line
    SESSIONS[sid] = state
    return _public(sid, state)


# ─── advance one turn ─────────────────────────────────────
@app.post("/session/turn")
def turn(req: TurnReq):
    state = SESSIONS.get(req.session_id)
    if not state:
        raise HTTPException(404, "unknown session")
    state["turn_input"] = req.text
    stage = state.get("stage", "greeting")

    # the fetch stage must not run until consent+OTP are verified
    if stage == "fetch" and not state.get("consent_granted"):
        c = consent_svc.request_consent(state.get("borrower", {}), state.get("loan", {}))
        state.setdefault("data", {})["consent_id"] = c["consent_id"]
        resp = _public(req.session_id, state)
        resp["consent"] = c                # UI shows the consent artifact + OTP box
        resp["needs_consent"] = True
        return resp

    _NODE[stage](state)
    state["turn_input"] = ""
    return _public(req.session_id, state)


# ─── consent / OTP (secure, on-screen) ────────────────────
@app.post("/consent/verify")
def consent_verify(req: ConsentVerifyReq):
    state = SESSIONS.get(req.session_id)
    if not state:
        raise HTTPException(404, "unknown session")
    res = consent_svc.verify_otp(req.consent_id, req.otp)
    if not res["ok"]:
        raise HTTPException(400, f"OTP verification failed: {res['reason']}")
    state["consent_granted"] = True
    # now run fetch → decision
    nodes.fetch_node(state)
    if state.get("stage") == "decision":
        nodes.decision_node(state)
    return _public(req.session_id, state)


# ─── helpers ──────────────────────────────────────────────
def _cost_total(state: AgentState) -> float:
    return round(sum(c["inr"] for c in state.get("cost_log", [])), 2)


def _public(sid: str, state: AgentState) -> dict:
    return {
        "session_id": sid,
        "stage": state.get("stage"),
        "agent_reply": state.get("agent_reply"),
        "language": state.get("borrower", {}).get("language"),
        "borrower": state.get("borrower"),
        "loan": state.get("loan"),
        "data": state.get("data"),
        "decision": state.get("decision"),
        "cost_inr": _cost_total(state),
        "cost_log": state.get("cost_log"),
    }


if __name__ == "__main__":        # pragma: no cover
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
