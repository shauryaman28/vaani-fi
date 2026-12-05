"""
Labelled SANDBOX data. Returned by the data services when USE_SANDBOX=true so
the whole journey runs with no regulated onboarding. Every record here is
synthetic and clearly marked sandbox=True.
"""

SANDBOX_GST = {
    "sandbox": True,
    "gstin": "09ABCDE1234F1Z5",
    "legal_name": "Rajesh Kumar Kirana Store",
    "annual_turnover": 4620000,          # ₹46.2 L
    "filings_on_time": 11,
    "filings_total": 12,
    "vintage_years": 3.4,
    "status": "Active",
}

SANDBOX_BANK = {
    "sandbox": True,
    "avg_monthly_balance": 118000,       # ₹1.18 L
    "monthly_inflow": 390000,            # ₹3.9 L
    "monthly_outflow": 314000,
    "inflow_outflow_ratio": 1.24,
    "cheque_bounces_6m": 0,
    "months_observed": 6,
}
