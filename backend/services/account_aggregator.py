"""
Sahamati Account Aggregator (AA) client — bank cash-flow data.

The real AA flow (FIU → consent → FI data request → FI data fetch) requires
regulated FIU onboarding with a licensed AA (Finvu, OneMoney, etc.). The method
signatures and request shapes below match that flow; when live credentials are
absent (or USE_SANDBOX=true) it returns labelled sandbox data so the app runs
end-to-end.
"""
from __future__ import annotations
import httpx
from .. import config
from ..data.sandbox import SANDBOX_BANK


def _live_configured() -> bool:
    return all([config.AA_FIU_ID, config.AA_CLIENT_ID, config.AA_CLIENT_SECRET])


def fetch_cashflow(consent_id: str) -> dict:
    """
    Return a cash-flow summary derived from the borrower's bank statements.
    Live path uses the AA consent_id to pull FI data; sandbox path returns
    synthetic-but-realistic figures.
    """
    if config.USE_SANDBOX or not _live_configured():
        return dict(SANDBOX_BANK)

    # ── live path (requires AA onboarding) ──
    try:                                                      # pragma: no cover
        headers = {
            "client_id": config.AA_CLIENT_ID,
            "client_secret": config.AA_CLIENT_SECRET,
            "x-fiu-id": config.AA_FIU_ID,
        }
        with httpx.Client(base_url=config.AA_BASE_URL, timeout=30) as c:
            # 1) request FI data against the approved consent
            c.post("/FI/request", headers=headers, json={"consentId": consent_id})
            # 2) fetch the delivered FI data
            r = c.post("/FI/fetch", headers=headers, json={"consentId": consent_id})
            raw = r.json()
        return _summarize(raw)
    except Exception as e:                                    # pragma: no cover
        return {**SANDBOX_BANK, "note": f"live_fetch_failed: {e}"}


def _summarize(raw: dict) -> dict:                            # pragma: no cover
    """Collapse raw AA transaction data into the summary the scorer needs."""
    # Placeholder for the real parser over FI transaction XML/JSON.
    return {
        "sandbox": False,
        "avg_monthly_balance": raw.get("avgBalance", 0),
        "monthly_inflow": raw.get("inflow", 0),
        "monthly_outflow": raw.get("outflow", 0),
        "inflow_outflow_ratio": round(
            raw.get("inflow", 0) / max(raw.get("outflow", 1), 1), 2),
        "cheque_bounces_6m": raw.get("bounces", 0),
        "months_observed": raw.get("months", 6),
    }
