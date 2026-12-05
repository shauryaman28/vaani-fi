"""
WhatsApp decision notification via Meta WhatsApp Business API.
Sandbox-safe: logs the message instead of sending when not configured.
"""
from __future__ import annotations
import httpx
from .. import config


def _configured() -> bool:
    return all([config.WHATSAPP_TOKEN, config.WHATSAPP_PHONE_ID])


def _format(borrower: dict, decision: dict) -> str:
    if decision.get("approved"):
        return (f"Vaani.Fi: Hi {borrower.get('name','')}, your loan of "
                f"₹{decision['sanctioned_amount']:,} is APPROVED at "
                f"{decision['interest_rate']}% for {decision['tenure_months']} months "
                f"(EMI ₹{decision['emi']:,}). Reply YES to proceed.")
    return (f"Vaani.Fi: Hi {borrower.get('name','')}, we could not approve this "
            f"application yet. {decision.get('rationale','')}")


def send_decision(borrower: dict, decision: dict) -> dict:
    msg = _format(borrower, decision)
    mobile = borrower.get("mobile", "")
    if config.USE_SANDBOX or not _configured():
        print(f"[whatsapp:sandbox] → {mobile or '(no number)'}: {msg}")
        return {"sent": False, "sandbox": True, "preview": msg}

    try:                                                      # pragma: no cover
        url = f"https://graph.facebook.com/v21.0/{config.WHATSAPP_PHONE_ID}/messages"
        headers = {"Authorization": f"Bearer {config.WHATSAPP_TOKEN}"}
        payload = {"messaging_product": "whatsapp", "to": mobile,
                   "type": "text", "text": {"body": msg}}
        with httpx.Client(timeout=20) as c:
            c.post(url, headers=headers, json=payload)
        return {"sent": True, "sandbox": False}
    except Exception as e:                                    # pragma: no cover
        return {"sent": False, "error": str(e), "preview": msg}
