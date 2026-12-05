"""LangGraph state schema for the Vaani.Fi underwriting agent."""
from typing import TypedDict, Optional, List, Literal


class Borrower(TypedDict, total=False):
    name: str
    business_type: str
    pan: str
    language: str          # BCP-47 primary subtag, e.g. "hi"
    mobile: str


class LoanIntent(TypedDict, total=False):
    amount: int            # requested principal (INR)
    purpose: str
    tenure_months: int


class FetchedData(TypedDict, total=False):
    gst: dict              # GSTN profile
    bank: dict             # AA cash-flow summary
    consent_id: str
    sandbox: bool


class Decision(TypedDict, total=False):
    approved: bool
    score: int             # 0–900
    sanctioned_amount: int
    interest_rate: float
    tenure_months: int
    emi: int
    rationale: str


class AgentState(TypedDict, total=False):
    """Shared state threaded through every node."""
    # control
    stage: Literal["greeting", "kyc", "intent", "fetch", "decision", "done"]
    turn_input: str                  # latest transcribed user utterance
    agent_reply: str                 # latest thing the agent says back
    history: List[dict]              # [{role, text}]

    # collected
    borrower: Borrower
    loan: LoanIntent
    data: FetchedData
    decision: Decision

    # bookkeeping
    consent_granted: bool
    awaiting_slot: Optional[str]     # which loan slot the agent just asked for
    cost_log: List[dict]             # [{item, inr}] accrued cost per loan
