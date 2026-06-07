import requests
import json
from config import MODEL, OLLAMA_URL

INTENT_PROMPT = """Classify this user command into EXACTLY one category.
Return ONLY valid JSON.
Categories: CHAT, OS_ACTION, FILE_OP, BROWSER, MEDIA, TERMINAL, MULTI_STEP, MEMORY, SCREEN
Command: "{command}"
Return JSON: {{"intent": "CATEGORY", "target": "what to act on"}}"""

def classify(command: str, context: str = "") -> dict:
    """Fast keyword match FIRST to prevent LLM hallucinations and reduce latency to 0ms."""
    cmd = command.lower().strip()

    # ── 1. THE FAST-PATH ROUTER (Bypasses LLM entirely) ──
    if " and " in cmd or " then " in cmd:
        return {"intent": "MULTI_STEP", "target": command}
        
    if any(cmd.startswith(w) for w in ["open ", "launch ", "start ", "close ", "quit "]):
        return {"intent": "OS_ACTION", "target": command}
        
    if any(w in cmd for w in ["youtube", "google", "search ", "browse "]):
        return {"intent": "BROWSER", "target": command}
        
    if any(cmd.startswith(w) for w in ["play ", "pause", "skip", "next", "prev", "volume", "mute"]):
        return {"intent": "MEDIA", "target": command}
        
    if any(w in cmd for w in ["screen", "focus", "what's on"]):
        return {"intent": "SCREEN", "target": command}

    # ── 2. THE SLOW-PATH (Uses LLM only for complex chat/questions) ──
    payload = {
        "model": MODEL,
        "prompt": INTENT_PROMPT.format(command=command),
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.0, "num_predict": 100}
    }

    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=5)
        text = r.json().get("response", "").strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(text[start:end])
    except Exception:
        pass

    return {"intent": "CHAT", "target": command}