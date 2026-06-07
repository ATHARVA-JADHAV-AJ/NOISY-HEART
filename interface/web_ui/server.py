from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit
import threading
import sys, os

sys.path.insert(0, os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../..")
))

from core.brain import think
from core.intent import classify
from core.planner import Planner
from core.safety import SafetyGuard
from tools.app_finder import AppFinder
from tools.os_tools import OSTools
from tools.media import MediaController
from tools.input_control import InputController
from perception.screen import ScreenReader
from perception.focus import AppFocuser
from memory.long_term import LongTermMemory

app    = Flask(__name__)
app.config["SECRET_KEY"] = "noisyheart_secret"
sio    = SocketIO(app, cors_allowed_origins="*",
                  async_mode="threading")

# Shared state
state = {
    "history":  [],
    "os":       OSTools(),
    "media":    MediaController(),
    "screen":   ScreenReader(),
    "memory":   LongTermMemory(),
    "planner":  Planner(),
    "inp":      InputController(),
    "focuser":  AppFocuser(),
}


@app.route("/")
def index():
    return render_template("index.html")


@sio.on("command")
def handle_command(data):
    user_input = data.get("text", "").strip()
    if not user_input:
        return
@app.route("/sysinfo")
def sysinfo():
    from flask import jsonify
    import psutil
    vm  = psutil.virtual_memory()
    win = state["screen"].active_window()
    return jsonify({
        "cpu":      f"{psutil.cpu_percent()}%",
        "ram_used": f"{vm.used/1e9:.1f}GB",
        "ram_total":f"{vm.total/1e9:.1f}GB",
        "window":   win
    })
    emit("status", {"msg": "thinking"})

    def process():
        ctx         = state["screen"].build_context()
        intent_data = classify(user_input, ctx)
        intent      = intent_data.get("intent", "CHAT")

        result = _execute(intent_data, user_input, ctx)

        if result:
            emit("response", {
                "text":   result,
                "intent": intent,
                "type":   "action"
            }, broadcast=False)
            state["memory"].log(user_input,
                                result, intent)
        else:
            # Stream LLM response
            emit("response_start", {}, broadcast=False)
            mem_ctx = (ctx + "\n"
                       + state["memory"].context_summary())

            full_ctx  = mem_ctx
            full_resp = ""

            import requests as req, json
            from config import OLLAMA_URL, MODEL

            history = state["history"][-8:]
            full    = (
                f"You are Noisy Heart, a JARVIS-like AI.\n"
                f"[CONTEXT]\n{full_ctx}\n[CHAT]\n"
            )
            for t in history:
                role  = ("You" if t["role"] == "user"
                         else "NH")
                full += f"{role}: {t['content']}\n"
            full += f"You: {user_input}\nNH:"

            payload = {
                "model": MODEL, "prompt": full,
                "stream": True,
                "options": {"temperature": 0.7,
                            "num_predict": 400}
            }
            try:
                r = req.post(
                    OLLAMA_URL, json=payload,
                    stream=True, timeout=120
                )
                for line in r.iter_lines():
                    if not line:
                        continue
                    d     = json.loads(line.decode())
                    chunk = d.get("response", "")
                    full_resp += chunk
                    emit("response_chunk",
                         {"text": chunk})
                    if d.get("done"):
                        break
            except Exception as e:
                full_resp = f"[Error] {e}"

            emit("response_end",
                 {"text": full_resp})
            state["memory"].log(
                user_input, full_resp, intent
            )
            state["history"].append(
                {"role": "user",
                 "content": user_input}
            )
            state["history"].append(
                {"role": "assistant",
                 "content": full_resp}
            )
            if len(state["history"]) > 20:
                state["history"] = \
                    state["history"][-20:]

        emit("status", {"msg": "ready"})

    threading.Thread(target=process,
                     daemon=True).start()


def _execute(intent_data, user_input, ctx) -> str:
    intent = intent_data.get("intent", "CHAT")
    target = intent_data.get("target", user_input)
    cmd    = user_input.lower()

    if intent == "MULTI_STEP":
        steps   = state["planner"].plan(user_input, ctx)
        results = []
        emit("plan", {"steps": steps})
        for step in steps:
            if step.get("blocked"):
                results.append(f"[BLOCKED] {step['reason']}")
                continue
            emit("step_start",
                 {"step": step["step"],
                  "desc": step["desc"]})
            r = _run_step(step, ctx)
            results.append(r)
            emit("step_done",
                 {"step": step["step"], "result": r})
        return " → ".join(results)

    if intent == "OS_ACTION":
        if any(w in cmd for w in
               ["open", "launch", "start"]):
            app_name = (target
                        .replace("open","")
                        .replace("launch","")
                        .replace("start","")
                        .strip())
            result = state["os"].open_app(app_name)
            if "Launched" in result or "Opened" in result:
                state["memory"].log_app_use(app_name)
            return result
        elif any(w in cmd for w in
                 ["close", "quit", "kill"]):
            app_name = (target.replace("close","")
                        .replace("quit","")
                        .strip())
            return state["os"].close_app(app_name)
        elif "volume" in cmd:
            if "up" in cmd:
                return state["media"].volume_up()
            elif "down" in cmd:
                return state["media"].volume_down()
            elif "mute" in cmd:
                return state["media"].mute()
        elif any(w in cmd for w in
                 ["cpu","ram","memory","system","info"]):
            info = state["os"].system_info()
            return (f"CPU {info['cpu']} | "
                    f"RAM {info['ram_used']}/"
                    f"{info['ram_total']} "
                    f"({info['ram_pct']}) | "
                    f"Disk free {info['disk_free']}")

    if intent == "MEDIA":
        if "pause" in cmd or \
           ("play" in cmd and "list" not in cmd):
            return state["media"].play_pause()
        elif "next" in cmd or "skip" in cmd:
            return state["media"].next()
        elif "prev" in cmd or "back" in cmd:
            return state["media"].prev()
        elif "forward" in cmd:
            return state["media"].seek_fwd()
        elif "mute" in cmd:
            return state["media"].mute()
        elif "full" in cmd:
            return state["media"].fullscreen()

    if intent == "SCREEN":
        if "focus" in cmd:
            app = (target.replace("focus","")
                   .replace("on","").strip())
            ok  = state["focuser"].focus_app(app)
            return (f"Focused on {app}"
                    if ok else
                    f"Could not find {app}")
        else:
            return state["screen"].ocr()[:400]

    if intent == "BROWSER":
        import webbrowser
        if "youtube" in cmd:
            q = (cmd.replace("open","")
                 .replace("youtube","")
                 .replace("go to","").strip())
            url = ("https://youtube.com/results"
                   f"?search_query={q.replace(' ','+')}"
                   if q else "https://youtube.com")
            webbrowser.open(url)
            return f"Opened YouTube"
        elif any(w in cmd for w in
                 ["google","search"]):
            q = (cmd.replace("google","")
                 .replace("search","")
                 .replace("for","").strip())
            webbrowser.open(
                "https://google.com"
                f"/search?q={q.replace(' ','+')}"
            )
            return f"Searching: {q}"
        else:
            for word in user_input.split():
                if "." in word or "http" in word:
                    webbrowser.open(word)
                    return f"Opened {word}"
            webbrowser.open(
                "https://google.com/search"
                f"?q={user_input.replace(' ','+')}"
            )
            return f"Searched: {user_input}"

    if intent == "MEMORY":
        if "remember" in cmd:
            content = (user_input.replace("remember","")
                       .strip())
            state["memory"].remember(
                content[:50], content
            )
            return f"Remembered: {content}"
        elif any(w in cmd for w in
                 ["recall","what do you know",
                  "memory"]):
            return state["memory"].context_summary()

    return None   # → fall to LLM


def _run_step(step, ctx) -> str:
    fake = {
        "intent": step.get("action", "CHAT"),
        "target": step.get("cmd", ""),
        "steps":  [],
        "needs_browser": False,
        "confirm": False
    }
    r = _execute(fake, step.get("cmd",""), ctx)
    return r or "done"


def run_server():
    sio.run(app, host="127.0.0.1",
            port=5000, debug=False)


if __name__ == "__main__":
    run_server()