"""
The five LangGraph nodes of the Vaani.Fi underwriting agent.

Each node takes the shared AgentState, does its work (talking to Gemini and/or
the data services), appends its cost, and returns the updated state.
"""
from __future__ import annotations
import json
import re
from .state import AgentState
from . import gemini_client as gem
from . import i18n
from ..services import consent as consent_svc
from ..services import account_aggregator as aa
from ..services import gstn
from ..services import scoring
from ..services import whatsapp

# Per-step unit cost (INR). Mirrors docs/cost_model.md and the frontend meter.
COST = {
    "stt": 2.40, "llm": 0.85, "tts": 1.60,
    "aa": 10.00, "gstn": 2.00, "wa": 0.68, "infra": 1.50,
}


def _say(state: AgentState, text: str) -> None:
    state.setdefault("history", []).append({"role": "agent", "text": text})
    state["agent_reply"] = text
    _bill(state, "llm"); _bill(state, "tts")


def _heard(state: AgentState, text: str) -> None:
    state.setdefault("history", []).append({"role": "user", "text": text})
    _bill(state, "stt")


def _bill(state: AgentState, item: str) -> None:
    """Record the per-loan unit cost for a category, once per loan.

    STT/LLM/TTS recur across turns, but the unit-cost model (docs/cost_model.md
    and the frontend meter) reports one representative figure per category per
    underwritten loan, so each category is billed once here to stay consistent.
    """
    log = state.setdefault("cost_log", [])
    if any(c["item"] == item for c in log):
        return
    log.append({"item": item, "inr": COST[item]})


_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
             "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twenty": 20,
             "twenty-four": 24, "twenty four": 24, "thirty": 30, "thirty-six": 36}
# longest keys first so "twenty-four" is matched before "four"
_WORD_ITEMS = sorted(_WORD_NUM.items(), key=lambda kv: -len(kv[0]))


# phrases people wrap a name in, stripped so we keep just the name
_NAME_NOISE = [
    "mera naam", "my name is", "i am ", "i'm ", "this is ", "myself ",
    "naam ", " hai", " hoon", " hu", "मेरा नाम", "मेरा", "नाम", "मैं",
    "हूँ", "हूं", "है", "என் பெயர்", "பெயர்", "நான்",
]


def _clean_name(text: str) -> str:
    """Strip "mera naam ... hai" / "my name is ..." wrappers, keep the name."""
    t = " " + (text or "").strip() + " "
    for noise in _NAME_NOISE:
        t = re.sub(re.escape(noise), " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+", " ", t).strip(" .,।!?")
    words = t.split()
    return " ".join(words[:3]) if words else (text or "").strip()


def _regex_slots(text: str) -> dict:
    """Best-effort slot extraction without an LLM (digits + common words)."""
    t = text.lower()
    out: dict = {}
    # amount: "3 lakh" / "three lakh" / "300000"
    for word, mult in (("crore", 10_000_000), ("lakh", 100_000), ("thousand", 1_000)):
        m = re.search(r"(\d+)\s*" + word, t)
        if m:
            out["amount"] = int(m.group(1)) * mult; break
        for w, n in _WORD_ITEMS:
            if re.search(rf"\b{w}\b\s*{word}", t):
                out["amount"] = n * mult; break
        if "amount" in out:
            break
    if "amount" not in out:
        m = re.search(r"\b(\d{4,})\b", t.replace(",", ""))
        if m:
            out["amount"] = int(m.group(1))
    # tenure: "24 months" / "twenty-four months"
    m = re.search(r"(\d+)\s*(month|months|mahine|माह|महीने|மாத)", t)
    if m:
        out["tenure_months"] = int(m.group(1))
    else:
        for w, n in _WORD_ITEMS:
            if re.search(rf"\b{w}\b\s*(month|months)", t):
                out["tenure_months"] = n; break
    return out


# ─── Node 1: Greeting (+ language detect) ────────────────────
def greeting_node(state: AgentState) -> AgentState:
    lang = state.get("borrower", {}).get("language", "en")
    if state.get("turn_input"):
        _heard(state, state["turn_input"])
        # extract the name from the first utterance via Gemini, then clean it
        parsed = gem.understand(
            system="Extract ONLY the person's name from their reply (no extra words). "
                   "Return JSON {\"name\": \"...\"}.",
            user=state["turn_input"], as_json=True,
        )
        try:
            extracted = json.loads(parsed).get("name")
        except Exception:
            extracted = None
        name = _clean_name(extracted or state["turn_input"])
        state.setdefault("borrower", {})["name"] = name
        state["stage"] = "kyc"
        _say(state, i18n.t(lang, "nice_to_meet", name=name))
    else:
        _say(state, i18n.t(lang, "greeting"))
        state["stage"] = "greeting"
    return state


# ─── Node 2: KYC capture ─────────────────────────────────────
def kyc_node(state: AgentState) -> AgentState:
    lang = state.get("borrower", {}).get("language", "en")
    _heard(state, state.get("turn_input", ""))
    state.setdefault("borrower", {})["business_type"] = state.get("turn_input", "")
    state["stage"] = "intent"
    state["awaiting_slot"] = "amount"
    _say(state, i18n.t(lang, "ask_amount"))
    return state


# ─── Node 3: Loan intent ─────────────────────────────────────
def intent_node(state: AgentState) -> AgentState:
    lang = state.get("borrower", {}).get("language", "en")
    _heard(state, state.get("turn_input", ""))
    loan = state.setdefault("loan", {})
    # Gemini parses free-form "three lakh rupees" → 300000, etc.
    parsed = gem.understand(
        system=("Parse the loan request. Return JSON "
                "{\"amount\": <int rupees or null>, \"purpose\": <str or null>, "
                "\"tenure_months\": <int or null>}."),
        user=state.get("turn_input", ""), as_json=True,
    )
    try:
        slots = json.loads(parsed)
    except Exception:
        slots = {}
    for k in ("amount", "purpose", "tenure_months"):
        if slots.get(k):
            loan[k] = slots[k]

    # deterministic fallback so the app runs even without a Gemini key
    fb = _regex_slots(state.get("turn_input", ""))
    for k, v in fb.items():
        loan.setdefault(k, v)

    # if the user was answering a specific slot and extraction missed it,
    # take the raw utterance for the text slot (purpose)
    awaiting = state.get("awaiting_slot")
    if awaiting == "purpose" and not loan.get("purpose"):
        loan["purpose"] = state.get("turn_input", "").strip()

    order = ("amount", "purpose", "tenure_months")
    missing = [k for k in order if not loan.get(k)]
    if missing:
        prompts = {
            "amount": i18n.t(lang, "ask_amount"),
            "purpose": i18n.t(lang, "ask_purpose"),
            "tenure_months": i18n.t(lang, "ask_tenure"),
        }
        state["awaiting_slot"] = missing[0]
        _say(state, prompts[missing[0]])
        state["stage"] = "intent"
    else:
        state["awaiting_slot"] = None
        state["stage"] = "fetch"
        _say(state, i18n.t(lang, "consent"))
    return state


# ─── Node 4: Consent-gated data fetch ────────────────────────
def fetch_node(state: AgentState) -> AgentState:
    """
    Requires consent + OTP BEFORE any data pull.
    Security: the OTP is collected on-screen (see services/consent.py) and is
    never requested or spoken through the voice channel.
    """
    if not state.get("consent_granted"):
        # The API layer drives the on-screen consent/OTP step; the graph will be
        # re-entered with consent_granted=True once verified.
        state["stage"] = "fetch"
        state["agent_reply"] = "AWAITING_CONSENT"
        return state

    borrower = state.get("borrower", {})
    gst = gstn.fetch_returns(pan=borrower.get("pan", ""))
    _bill(state, "gstn")
    bank = aa.fetch_cashflow(consent_id=state.get("data", {}).get("consent_id", ""))
    _bill(state, "aa")

    state.setdefault("data", {}).update({"gst": gst, "bank": bank})
    state["stage"] = "decision"
    return state


# ─── Node 5: Gemini-assisted decision ────────────────────────
def decision_node(state: AgentState) -> AgentState:
    loan = state.get("loan", {})
    data = state.get("data", {})
    result = scoring.assess(
        gst=data.get("gst", {}),
        bank=data.get("bank", {}),
        requested_amount=loan.get("amount", 0),
        tenure_months=loan.get("tenure_months", 24),
    )
    # Gemini writes a short, borrower-friendly rationale in their language
    lang = state.get("borrower", {}).get("language", "en")
    rationale = gem.understand(
        system=(f"In {i18n.lang_name(lang)}, write ONE warm sentence telling the "
                f"applicant their loan decision and the key reason. Be concrete and kind."),
        user=json.dumps(result),
    )
    result["rationale"] = rationale or result.get("rationale", "")
    state["decision"] = result

    name = state.get("borrower", {}).get("name", "")
    if result["approved"]:
        _say(state, i18n.t(lang, "approved", name=name))
    else:
        _say(state, i18n.t(lang, "declined", name=name))

    # notify via WhatsApp (sandbox-safe)
    whatsapp.send_decision(state.get("borrower", {}), result)
    _bill(state, "wa"); _bill(state, "infra")
    state["stage"] = "done"
    return state
