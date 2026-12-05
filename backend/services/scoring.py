"""
Credit scoring — turns GST + bank signals into a 0–900 score and a decision.

Transparent, rule-based feature scoring (explainable to a loan officer and to
the borrower). Gemini is used separately to *narrate* the decision; the number
itself is deterministic and auditable.
"""
from __future__ import annotations

# policy knobs
BASE_RATE = 14.5          # % p.a.
APPROVE_THRESHOLD = 620
MAX_MULTIPLE_OF_TURNOVER = 0.25


def _emi(principal: int, annual_rate: float, months: int) -> int:
    r = annual_rate / 100 / 12
    if r == 0:
        return round(principal / months)
    f = (1 + r) ** months
    return round(principal * r * f / (f - 1))


def assess(gst: dict, bank: dict, requested_amount: int, tenure_months: int) -> dict:
    score = 300  # floor

    # GST filing regularity (max +160)
    total = gst.get("filings_total", 12) or 12
    on_time = gst.get("filings_on_time", 0)
    score += int(160 * (on_time / total))

    # business vintage (max +80)
    score += int(min(gst.get("vintage_years", 0) / 5, 1) * 80)

    # cash-flow ratio (max +180)
    ratio = bank.get("inflow_outflow_ratio", 1.0)
    score += int(min(max(ratio - 1, 0) / 0.5, 1) * 180)

    # bounces penalty (−40 each, floor 0)
    score -= 40 * bank.get("cheque_bounces_6m", 0)

    # balance cushion (max +60)
    score += int(min(bank.get("avg_monthly_balance", 0) / 150000, 1) * 60)

    score = max(300, min(900, score))

    # sanctioned amount capped by turnover
    turnover = gst.get("annual_turnover", 0)
    cap = int(turnover * MAX_MULTIPLE_OF_TURNOVER)
    sanctioned = min(requested_amount, cap) if cap else requested_amount

    approved = score >= APPROVE_THRESHOLD and sanctioned > 0
    # risk-based pricing: better score → lower rate
    rate = round(BASE_RATE - min((score - APPROVE_THRESHOLD) / 100, 2.0), 2) if approved else BASE_RATE
    tenure = tenure_months or 24

    return {
        "approved": approved,
        "score": score,
        "sanctioned_amount": sanctioned if approved else 0,
        "interest_rate": rate,
        "tenure_months": tenure,
        "emi": _emi(sanctioned, rate, tenure) if approved else 0,
        "rationale": _why(approved, score, on_time, total, ratio),
    }


def _why(approved, score, on_time, total, ratio) -> str:
    if approved:
        return (f"Approved (score {score}). Regular GST filing "
                f"({on_time}/{total}) and healthy cash-flow ratio ({ratio}x).")
    return (f"Below policy threshold (score {score}). Improving filing "
            f"regularity and cash-flow buffer would raise eligibility.")
