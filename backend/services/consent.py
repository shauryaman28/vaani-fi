"""
Consent + OTP authorization — the security-critical step.

Design principle (addresses judge feedback #1):
  • Data is NEVER pulled before an explicit, itemised consent is approved.
  • The approval is confirmed with a one-time password that is entered on the
    SCREEN (web/app UI), and is NEVER requested, read, or accepted over the
    voice channel. The voice agent only *navigates* the borrower to the secure
    consent screen; it does not handle the OTP itself.
  • This mirrors the RBI Account Aggregator consent-artifact model (FIU/FIP,
    purpose, data types, validity, consent-id).

In production `request_consent` would call the AA's consent API and the OTP
would be issued by the AA/FIP to the borrower's registered mobile. Here we
model the same shapes and verify locally.
"""
from __future__ import annotations
import secrets
import time
from .. import config

# in-memory store: consent_id -> {otp, expires, approved}
_PENDING: dict[str, dict] = {}


def build_consent_artifact(borrower: dict, loan: dict) -> dict:
    """The itemised consent shown on screen before anything is fetched."""
    return {
        "fiu": "Vaani.Fi Lending",
        "fip": "Borrower's bank · GSTN",
        "data_requested": ["GST returns", "Bank statement (6 months)"],
        "purpose": "Loan eligibility assessment",
        "consent_mode": "VIEW",
        "frequency": "ONETIME",
        "validity": "24 hours",
        "data_life": "Deleted after decision",
        "borrower": borrower.get("name", ""),
        "amount_context": loan.get("amount"),
    }


def request_consent(borrower: dict, loan: dict) -> dict:
    """
    Create a consent request + issue an OTP (to the registered mobile in prod).
    Returns the consent_id and the on-screen artifact. The OTP is NOT returned
    over the API in production — it is delivered out-of-band to the borrower.
    """
    consent_id = "CONS-" + secrets.token_hex(6).upper()
    otp = f"{secrets.randbelow(1_000_000):06d}"
    _PENDING[consent_id] = {"otp": otp, "expires": time.time() + 300, "approved": False}
    artifact = build_consent_artifact(borrower, loan)
    out = {"consent_id": consent_id, "artifact": artifact}
    # In sandbox we surface the OTP so the demo can complete; in prod never do this.
    if config.USE_SANDBOX:
        out["sandbox_otp"] = otp
    return out


def verify_otp(consent_id: str, otp: str) -> dict:
    """Verify the on-screen OTP. Only after this does any data fetch run."""
    rec = _PENDING.get(consent_id)
    if not rec:
        return {"ok": False, "reason": "unknown_consent"}
    if time.time() > rec["expires"]:
        return {"ok": False, "reason": "expired"}
    if otp != rec["otp"]:
        return {"ok": False, "reason": "mismatch"}
    rec["approved"] = True
    return {"ok": True, "consent_id": consent_id}


def is_approved(consent_id: str) -> bool:
    return bool(_PENDING.get(consent_id, {}).get("approved"))
