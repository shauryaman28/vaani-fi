# Vaani.Fi — 90-Second Demo Video Script & Shot List

**Goal:** prove a *working* Gemini voice loop, the secure consent/OTP pattern,
multilingual + noisy robustness, and clear economics — the four things judges score.

**Format:** 1–2 min, screen-record + voiceover. Record the phone/web UI; keep the
engine panel visible so the pipeline, score and cost meter show.

---

### [0:00–0:10] Hook
- **On screen:** Vaani.Fi welcome screen.
- **VO:** "63 million Indian MSMEs can't get a loan because of forms, documents
  and language. Vaani.Fi fixes that — you just talk."

### [0:10–0:30] Voice application (Hindi) — *do this in a slightly noisy room*
- **Action:** Tap mic. Speak in **Hindi**: name → "किराना दुकान" → "तीन लाख रुपये"
  → purpose → tenure. Agent replies by voice each time.
- **VO:** "The borrower speaks naturally, in Hindi, even with background noise.
  Gemini understands and the LangGraph agent collects everything it needs."
- **Capture:** background market/traffic sound to evidence noise robustness.

### [0:30–0:45] Secure consent + OTP
- **Action:** Consent screen appears → show the AA consent card → tap **Approve**
  → **type** the OTP on screen → Verify.
- **VO (emphasise):** "Consent is explicit and itemised. The OTP is entered on
  screen — never spoken — so the voice channel can't leak it."

### [0:45–1:00] Data + decision
- **Action:** Pipeline lights up → GST + bank data fill (point out SANDBOX label)
  → score animates → **Loan Approved** with amount, rate, EMI → WhatsApp notice.
- **VO:** "Gemini scores GST filing and bank cash-flow, and returns a decision —
  by voice and WhatsApp — in under five minutes."

### [1:00–1:15] Switch language (Tamil) — quick
- **Action:** Restart, switch to **Tamil**, show the agent greet + one exchange in Tamil.
- **VO:** "Same journey, any language — Hindi, Tamil, Telugu, Marathi, English."

### [1:15–1:30] Economics + close
- **Action:** Point to the cost meter: **≈ ₹19 per loan**.
- **VO:** "About eighteen rupees to underwrite a loan, versus hundreds manually.
  Vaani.Fi — credit for every small business, in every language. Built on Google Gemini."

---

### Recording tips
- Use the **real backend** for at least the Hindi run (shows live Gemini): run
  `uvicorn backend.main:app` with your `GEMINI_API_KEY`, then the frontend.
- If you record the hosted demo link instead, say "interactive prototype" in VO.
- Keep it under the 2-minute limit. Export MP4. Upload to YouTube (unlisted) or Drive and add the link to the submission.
