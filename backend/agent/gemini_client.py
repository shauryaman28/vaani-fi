"""
Gemini client for Vaani.Fi — direct REST calls to the Gemini API.

Why REST (not an SDK): gemini-3.8-flash is a *thinking* model whose default
reasoning effort adds latency. For a real-time voice agent we force
thinking_level="low" (Google's recommended setting for chat / low-latency /
high-throughput apps) and apply a hard timeout, so the agent always replies
fast and can never hang the conversation. Any error or timeout falls back to a
safe deterministic response, so the app runs even without a key.

Three capabilities:
  - understand() : reason over the conversation / parse slots (LLM)
  - transcribe() : speech-to-text via Gemini native audio understanding
  - synthesize() : hand-off payload for client-side / Live TTS
"""
from __future__ import annotations
import base64
import json
import httpx
from .. import config

_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
_TIMEOUT = 20.0            # seconds — hard cap so a call never hangs the agent
_THINKING = "low"          # low latency for conversational turns


def _endpoint() -> str:
    return f"{_BASE}/{config.GEMINI_MODEL}:generateContent"


def _post(parts: list[dict], *, as_json: bool) -> str:
    """One generateContent call. Returns the model's text, or '' on failure."""
    if not config.gemini_ready():
        return ""
    gen_cfg: dict = {"thinkingConfig": {"thinkingLevel": _THINKING}}
    # Gemini 3 drops temperature/top_p/top_k/candidate_count — don't send them.
    if as_json:
        gen_cfg["responseMimeType"] = "application/json"
    body = {"contents": [{"parts": parts}], "generationConfig": gen_cfg}
    try:
        r = httpx.post(
            _endpoint(),
            params={"key": config.GEMINI_API_KEY},
            headers={"Content-Type": "application/json"},
            json=body,
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        data = r.json()
        cand = (data.get("candidates") or [{}])[0]
        out = []
        for p in cand.get("content", {}).get("parts", []):
            # skip internal "thought" parts; keep answer text
            if p.get("text") and not p.get("thought"):
                out.append(p["text"])
        return "".join(out).strip()
    except Exception:
        return ""


def understand(system: str, user: str, *, as_json: bool = False) -> str:
    """Single-shot reasoning call. Returns text (or JSON string), fallback-safe."""
    text = _post([{"text": f"{system}\n\n{user}"}], as_json=as_json)
    if text:
        return text
    return _fallback(as_json)


def transcribe(audio_bytes: bytes, language_hint: str = "hi") -> str:
    """Speech-to-text via Gemini native audio (single-file understanding)."""
    lang = config.SUPPORTED_LANGUAGES.get(language_hint, "")
    b64 = base64.b64encode(audio_bytes).decode()
    text = _post([
        {"text": f"Transcribe this {lang} speech verbatim. Return only the transcript."},
        {"inlineData": {"mimeType": "audio/wav", "data": b64}},
    ], as_json=False)
    return text or "[transcription unavailable]"


def synthesize(text: str, language: str = "hi") -> dict:
    """Payload the client uses to speak (Web Speech API / Gemini Live TTS)."""
    return {"text": text, "language": language}


def _fallback(as_json: bool) -> str:
    """Deterministic stand-in when no key is set or a call fails/times out."""
    if as_json:
        return json.dumps({"ok": True, "note": "sandbox-fallback"})
    return "Thank you. Let's continue with your application."
