"""Central configuration, loaded from environment (.env)."""
import os
from dotenv import load_dotenv

load_dotenv()


def _bool(key: str, default: bool) -> bool:
    return os.getenv(key, str(default)).strip().lower() in ("1", "true", "yes", "y")


# ─── Gemini ───────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

# ─── Run mode ─────────────────────────────────────────────
USE_SANDBOX = _bool("USE_SANDBOX", True)

# ─── Account Aggregator ───────────────────────────────────
AA_BASE_URL = os.getenv("AA_BASE_URL", "https://api.sandbox.sahamati.org.in")
AA_FIU_ID = os.getenv("AA_FIU_ID", "")
AA_CLIENT_ID = os.getenv("AA_CLIENT_ID", "")
AA_CLIENT_SECRET = os.getenv("AA_CLIENT_SECRET", "")

# ─── GSTN ─────────────────────────────────────────────────
GSTN_BASE_URL = os.getenv("GSTN_BASE_URL", "https://api.sandbox.gst.gov.in")
GSTN_GSP_ID = os.getenv("GSTN_GSP_ID", "")
GSTN_GSP_SECRET = os.getenv("GSTN_GSP_SECRET", "")

# ─── WhatsApp ─────────────────────────────────────────────
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID", "")

# ─── Supabase ─────────────────────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# ─── Supported languages (BCP-47) ─────────────────────────
SUPPORTED_LANGUAGES = {
    "hi": "Hindi",
    "en": "English",
    "ta": "Tamil",
    "te": "Telugu",
    "mr": "Marathi",
}


def gemini_ready() -> bool:
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != "your_gemini_api_key_here"
