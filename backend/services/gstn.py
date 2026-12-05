"""
GSTN client — GST return / filing history.

Live access needs a GST Suvidha Provider (GSP) registration. Signatures match
the GSTN return-tracking API; sandbox path returns labelled synthetic data.
"""
from __future__ import annotations
import httpx
from .. import config
from ..data.sandbox import SANDBOX_GST


def _live_configured() -> bool:
    return all([config.GSTN_GSP_ID, config.GSTN_GSP_SECRET])


def fetch_returns(pan: str) -> dict:
    """Return a GST profile (turnover, filing regularity, vintage)."""
    if config.USE_SANDBOX or not _live_configured():
        return dict(SANDBOX_GST)

    try:                                                      # pragma: no cover
        headers = {"gsp-id": config.GSTN_GSP_ID, "gsp-secret": config.GSTN_GSP_SECRET}
        with httpx.Client(base_url=config.GSTN_BASE_URL, timeout=30) as c:
            # resolve GSTIN from PAN, then pull return-filing history
            g = c.get(f"/taxpayerapi/search?pan={pan}", headers=headers).json()
            gstin = g.get("gstin")
            r = c.get(f"/returns/track?gstin={gstin}", headers=headers).json()
        return _summarize(gstin, r)
    except Exception as e:                                    # pragma: no cover
        return {**SANDBOX_GST, "note": f"live_fetch_failed: {e}"}


def _summarize(gstin: str, r: dict) -> dict:                  # pragma: no cover
    filings = r.get("filings", [])
    on_time = sum(1 for f in filings if f.get("onTime"))
    return {
        "sandbox": False,
        "gstin": gstin,
        "legal_name": r.get("legalName", ""),
        "annual_turnover": r.get("annualTurnover", 0),
        "filings_on_time": on_time,
        "filings_total": len(filings) or 12,
        "vintage_years": r.get("vintageYears", 0),
        "status": r.get("status", "Active"),
    }
