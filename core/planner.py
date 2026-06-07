import requests
import json
from config import MODEL, OLLAMA_URL
from core.safety import SafetyGuard

class Planner:
    def __init__(self):
        self.guard = SafetyGuard()

    def plan(self, goal: str, ctx: str = "") -> list:
        prompt = f"""Break this goal into ordered executable steps.
Goal: {goal}
Context: {ctx}
Return ONLY a JSON array of objects.
Actions can be: OS_ACTION, BROWSER, MEDIA, TERMINAL, TYPE, HOTKEY, WAIT.

Example for 'open notepad and write hello':
[
  {{"step": 1, "action": "OS_ACTION", "command": "notepad", "desc": "Open Notepad"}},
  {{"step": 2, "action": "WAIT", "command": "2", "desc": "Wait for app"}},
  {{"step": 3, "action": "TYPE", "command": "hello", "desc": "Type text"}}
]
"""
        payload = {
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json", # CRITICAL: Forces JSON, prevents essay hallucinations
            "options": {"temperature": 0.0}
        }
        
        try:
            r = requests.post(OLLAMA_URL, json=payload, timeout=60)
            text = r.json().get("response", "[]")
            steps = json.loads(text)
            
            # Failsafe if Mistral outputs a single dictionary instead of an array
            if isinstance(steps, dict): 
                steps = [steps] 
                
            # Run safety checks on the generated steps
            safe_steps = []
            for s in steps:
                risk, reason = self.guard.check(s.get("command", ""))
                s["blocked"] = (risk == "BLOCKED")
                s["reason"] = reason if s["blocked"] else ""
                safe_steps.append(s)
                
            return safe_steps
            
        except Exception as e:
            print(f"[Planner Error] {e}")
            return [{"step": 1, "action": "CHAT", "command": goal, "desc": "Failed to plan."}]