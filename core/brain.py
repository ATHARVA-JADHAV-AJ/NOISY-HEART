import requests
import json
from config import MODEL, OLLAMA_URL

SYSTEM_PROMPT = """You are Noisy Heart — an advanced AI assistant like JARVIS.
You run locally. You have full OS control: apps, files, browser, keyboard, mouse.
You are concise, proactive, and decisive.

RULES:
1. Never delete system files or OS directories
2. For multi-step tasks, identify ALL prerequisites first
   (e.g. "open YouTube" = open browser first, then navigate)
3. Be brief — act more, talk less
4. If destructive action is requested, always confirm first
5. You can see the screen, read clipboard, and control input

Injected context will include: active window, screen content, memory."""

def think(prompt: str,
          history: list = [],
          context: str = "") -> str:

    ctx_block = (f"\n[CONTEXT]\n{context}\n"
                 if context else "")

    full = SYSTEM_PROMPT + ctx_block + "\n[CHAT]\n"
    for turn in history[-8:]:
        role = ("You" if turn["role"] == "user"
                else "Noisy Heart")
        full += f"{role}: {turn['content']}\n"
    full += f"You: {prompt}\nNoisy Heart:"

    payload = {
        "model":  MODEL,
        "prompt": full,
        "stream": True,
        "options": {
            "temperature":  0.7,
            "top_p":        0.9,
            "num_predict":  400,
        }
    }

    try:
        r = requests.post(
            OLLAMA_URL, json=payload,
            stream=True, timeout=120
        )
        out = ""
        for line in r.iter_lines():
            if not line:
                continue
            d = json.loads(line.decode())
            chunk = d.get("response", "")
            print(chunk, end="", flush=True)
            out += chunk
            if d.get("done"):
                break
        print()
        return out.strip()

    except requests.exceptions.ConnectionError:
        m = "[ERROR] Ollama offline. Run: ollama serve"
        print(m); return m
    except Exception as e:
        m = f"[ERROR] {e}"
        print(m); return m