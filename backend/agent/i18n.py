"""
Localized agent prompts, so Vaani replies in the borrower's own language
(not just English). Keyed by the BCP-47 primary subtag the frontend sends
("hi", "en", "ta", ...). Falls back to English for any unlisted language.
"""
from __future__ import annotations

# Full language name, used when asking Gemini to write the decision rationale.
LANG_NAME = {"hi": "Hindi", "en": "English", "ta": "Tamil",
             "te": "Telugu", "mr": "Marathi"}

STRINGS = {
    "en": {
        "greeting": "Namaste! I'm Vaani, your voice loan assistant. To begin, could you tell me your name?",
        "nice_to_meet": "Nice to meet you, {name}. What kind of business do you run?",
        "ask_amount": "Got it. How much loan amount do you need?",
        "ask_purpose": "And what will you use this loan for?",
        "ask_tenure": "Understood. Over how many months would you like to repay?",
        "consent": "To check your eligibility, I need your permission to securely view your GST and bank records.",
        "approved": "Congratulations, {name}! Based on your records, your loan is approved.",
        "declined": "Thank you, {name}. Based on your current records we can't approve this amount yet, but here's what would help.",
    },
    "hi": {
        "greeting": "नमस्ते! मैं वाणी हूँ, आपकी वॉइस लोन सहायक। शुरू करने के लिए, क्या आप अपना नाम बताएँगे?",
        "nice_to_meet": "आपसे मिलकर अच्छा लगा, {name}। आप कौन सा व्यापार करते हैं?",
        "ask_amount": "ठीक है। आपको कितने लोन की ज़रूरत है?",
        "ask_purpose": "यह लोन आप किस काम के लिए लेंगे?",
        "ask_tenure": "समझ गई। आप कितने महीनों में चुकाना चाहेंगे?",
        "consent": "आपकी पात्रता जाँचने के लिए, मुझे आपके GST और बैंक रिकॉर्ड सुरक्षित रूप से देखने की अनुमति चाहिए।",
        "approved": "बधाई हो, {name}! आपके रिकॉर्ड के आधार पर, आपका लोन मंज़ूर हो गया है।",
        "declined": "धन्यवाद, {name}। आपके मौजूदा रिकॉर्ड के आधार पर हम अभी यह राशि मंज़ूर नहीं कर सकते, लेकिन इससे मदद मिलेगी।",
    },
    "ta": {
        "greeting": "வணக்கம்! நான் வாணி, உங்கள் குரல் கடன் உதவியாளர். தொடங்க, உங்கள் பெயரைச் சொல்ல முடியுமா?",
        "nice_to_meet": "உங்களை சந்தித்ததில் மகிழ்ச்சி, {name}. நீங்கள் என்ன தொழில் செய்கிறீர்கள்?",
        "ask_amount": "சரி. உங்களுக்கு எவ்வளவு கடன் தேவை?",
        "ask_purpose": "இந்தக் கடனை எதற்காகப் பயன்படுத்துவீர்கள்?",
        "ask_tenure": "புரிந்தது. எத்தனை மாதங்களில் திருப்பிச் செலுத்த விரும்புகிறீர்கள்?",
        "consent": "உங்கள் தகுதியைச் சரிபார்க்க, உங்கள் GST மற்றும் வங்கி பதிவுகளைப் பாதுகாப்பாகப் பார்க்க அனுமதி தேவை.",
        "approved": "வாழ்த்துக்கள், {name}! உங்கள் பதிவுகளின் அடிப்படையில், உங்கள் கடன் அங்கீகரிக்கப்பட்டது.",
        "declined": "நன்றி, {name}. உங்கள் தற்போதைய பதிவுகளின் அடிப்படையில் இந்தத் தொகையை இப்போது அங்கீகரிக்க முடியவில்லை, ஆனால் இது உதவும்.",
    },
}


def t(lang: str, key: str, **kw) -> str:
    """Localized string for `key` in `lang`, formatted with kw. English fallback."""
    table = STRINGS.get(lang, STRINGS["en"])
    s = table.get(key) or STRINGS["en"][key]
    return s.format(**kw) if kw else s


def lang_name(lang: str) -> str:
    return LANG_NAME.get(lang, "English")
