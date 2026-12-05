# Vaani.Fi — Per-Loan Unit Economics

> Addresses the judges' note on *granular unit-cost breakdowns per underwritten loan.*

## Cost to underwrite **one** loan

| Component | Driver | Est. cost (₹) |
|---|---|---:|
| Speech-to-text | ~5 min audio in | 2.40 |
| Gemini reasoning | ~8k tokens in+out (`gemini-3.8-flash`) | 0.85 |
| Text-to-speech | agent voice out | 1.60 |
| Account Aggregator pull | 1 consent + FI fetch | 10.00 |
| GSTN return fetch | 1 GSP call | 2.00 |
| WhatsApp notice | 1 business message | 0.68 |
| Cloud Run compute | ~1 session | 1.50 |
| **Total** | | **≈ 19.03** |

These same figures drive the **live cost meter** in the frontend, which accrues
each line as the corresponding step runs.

## Why it matters

| | Manual underwriting (typical NBFC) | Vaani.Fi |
|---|---:|---:|
| Cost per loan assessed | ₹400 – ₹1,500 | **≈ ₹19** |
| Turnaround | 2 – 7 days | **< 5 min** |
| Staff touch | Multiple | Zero for standard cases |
| Reach | Branch + literate applicants | Any language, any phone |

At a **₹3,00,000** average ticket and **14.5%** APR, a single approved loan earns
far more in first-year interest than its ~₹19 underwriting cost — the model is
**gross-margin positive from loan one** and improves with scale as fixed Gemini
and infra costs amortise.

## Sensitivity

- The AA pull (₹10) is the largest line; batching or caching consents for repeat
  borrowers cuts it materially.
- Gemini cost scales with conversation length; capping turns and using Flash
  (not Pro) keeps LLM + STT + TTS under ₹5 combined.
- Declines cost less (no AA/GSTN pull if pre-screen fails), lowering blended cost.

_All figures are planning estimates for the prototype; finalise against live
vendor rate cards before production._
