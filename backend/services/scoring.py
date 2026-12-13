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


def _tier(score: int) -> str:
    """Risk band for the score. Thresholds track the realistic 300–780 range
    this model produces (not a flat 900) so the gauge actually discriminates."""
    if score < APPROVE_THRESHOLD:
        return "poor"
    if score < 680:
        return "fair"
    if score < 740:
        return "good"
    return "excellent"


def assess(gst: dict, bank: dict, requested_amount: int, tenure_months: int) -> dict:
    score = 300  # floor
    factors: list[dict] = []

    # GST filing regularity (max +160)
    total = gst.get("filings_total", 12) or 12
    on_time = gst.get("filings_on_time", 0)
    pts = int(160 * (on_time / total))
    score += pts
    factors.append({"key": "gst_regularity", "points": pts, "max": 160,
                    "detail": {"on_time": on_time, "total": total}})

    # business vintage (max +80)
    vintage = gst.get("vintage_years", 0)
    pts = int(min(vintage / 5, 1) * 80)
    score += pts
    factors.append({"key": "vintage", "points": pts, "max": 80,
                    "detail": {"years": vintage}})

    # cash-flow ratio (max +180)
    ratio = bank.get("inflow_outflow_ratio", 1.0)
    pts = int(min(max(ratio - 1, 0) / 0.5, 1) * 180)
    score += pts
    factors.append({"key": "cashflow", "points": pts, "max": 180,
                    "detail": {"ratio": ratio}})

    # bounces penalty (−40 each) — a conduct check, not a positive bucket
    bounces = bank.get("cheque_bounces_6m", 0)
    pts = -40 * bounces
    score += pts
    factors.append({"key": "bounces", "points": pts, "max": 0,
                    "detail": {"count": bounces}})

    # balance cushion (max +60)
    balance = bank.get("avg_monthly_balance", 0)
    pts = int(min(balance / 150000, 1) * 60)
    score += pts
    factors.append({"key": "balance", "points": pts, "max": 60,
                    "detail": {"balance": balance}})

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
        "risk_tier": _tier(score),
        "sanctioned_amount": sanctioned if approved else 0,
        "interest_rate": rate,
        "tenure_months": tenure,
        "emi": _emi(sanctioned, rate, tenure) if approved else 0,
        "factors": factors,
        "rationale": _why(approved, score, on_time, total, ratio),
    }


def _why(approved, score, on_time, total, ratio) -> str:
    if approved:
        return (f"Approved (score {score}). Regular GST filing "
                f"({on_time}/{total}) and healthy cash-flow ratio ({ratio}x).")
    return (f"Below policy threshold (score {score}). Improving filing "
            f"regularity and cash-flow buffer would raise eligibility.")
