import json
from urllib.parse import quote
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException
from models import TranslationRequest

router = APIRouter(prefix="/api", tags=["translator"])

# Offline safety phrasebook used if the translation service is unavailable.
PHRASES = {
    ("en","hi"): {"help":"मदद", "help me":"मेरी मदद करें", "where is the police station?":"पुलिस स्टेशन कहाँ है?", "call the police":"पुलिस को बुलाइए", "i need a doctor":"मुझे डॉक्टर चाहिए", "i am lost":"मैं रास्ता भटक गया हूँ", "where is the hospital?":"अस्पताल कहाँ है?"},
    ("hi","en"): {"मदद":"help", "मेरी मदद करें":"help me", "पुलिस को बुलाइए":"call the police", "मुझे डॉक्टर चाहिए":"i need a doctor", "मैं रास्ता भटक गया हूँ":"i am lost", "अस्पताल कहाँ है?":"where is the hospital?"},
    ("en","te"): {"help":"సహాయం", "help me":"నాకు సహాయం చేయండి", "call the police":"పోలీసులను పిలవండి", "i need a doctor":"నాకు డాక్టర్ కావాలి", "i am lost":"నేను దారి తప్పిపోయాను"},
    ("te","en"): {"సహాయం":"help", "నాకు సహాయం చేయండి":"help me", "పోలీసులను పిలవండి":"call the police", "నాకు డాక్టర్ కావాలి":"i need a doctor", "నేను దారి తప్పిపోయాను":"i am lost"},
}

def _offline(source, target, text):
    table = PHRASES.get((source, target), {})
    clean = text.strip().lower()
    if clean in table:
        return table[clean], True
    words = []
    for word in clean.split():
        words.append(table.get(word, word))
    return " ".join(words), False

@router.post("/translate")
def translate(payload: TranslationRequest):
    if payload.source == payload.target:
        return {"translation": payload.text, "provider": "identity", "fallback": False}

    try:
        url = (
            "https://translate.googleapis.com/translate_a/single"
            f"?client=gtx&sl={quote(payload.source)}&tl={quote(payload.target)}"
            f"&dt=t&q={quote(payload.text)}"
        )
        req = Request(url, headers={"User-Agent": "TouristSafetyDemo/1.0"})
        with urlopen(req, timeout=8) as response:
            raw = json.loads(response.read().decode("utf-8"))
        translated = "".join(part[0] for part in raw[0] if part and part[0])
        if translated.strip():
            return {"translation": translated, "provider": "online", "fallback": False}
    except Exception:
        pass

    translated, exact = _offline(payload.source, payload.target, payload.text)
    return {"translation": translated, "provider": "offline phrasebook", "fallback": True, "exact": exact}
