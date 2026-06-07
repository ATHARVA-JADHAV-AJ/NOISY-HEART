import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import webbrowser
import threading
import time

def run_terminal():
    from core.brain import think
    from core.intent import classify
    from core.planner import Planner
    from core.safety import SafetyGuard
    from tools.os_tools import OSTools
    from tools.media import MediaController
    from tools.input_control import InputController
    from perception.screen import ScreenReader
    from perception.focus import AppFocuser
    from memory.long_term import LongTermMemory
    from interface.terminal_ui import (
        banner, get_input, print_action,
        print_success, print_error,
        print_blocked, print_plan, print_help,
        print_response, console
    )
    
    banner()
    mem    = LongTermMemory()
    screen = ScreenReader()
    os_t   = OSTools()
    media  = MediaController()
    plan   = Planner()
    focus  = AppFocuser()
    inp    = InputController()
    hist   = []
    
    print_success("All systems online. Type 'help' for commands.")
    
    while True:
        try:
            user_input = get_input()
            if not user_input: continue
            
            cmd_lower = user_input.lower().strip()
            
            if cmd_lower in ["exit","quit","bye"]:
                console.print("[cyan]Noisy Heart offline.[/cyan]")
                break
            # FIX: Catch "help" or "rescan" even if surrounded by other words
            if "help" in cmd_lower:
                print_help(); continue
            if "rescan" in cmd_lower:
                os_t.finder.rescan()
                print_success("App cache rebuilt."); continue
                
            ctx = screen.build_context()
            
            # The intent is now guaranteed to be accurate because of our Fast-Path Router
            intent_data = classify(user_input, ctx)
            intent = str(intent_data.get("intent", "CHAT")).upper().strip()
            
            handled = False
            
            if intent == "OS_ACTION":
                if any(w in cmd_lower for w in ["open","launch","start"]):
                    app = cmd_lower.replace("open","").replace("launch","").replace("start","").strip()
                    print_action("Opening", app)
                    r = os_t.open_app(app)
                    print_success(r)
                    mem.log_app_use(app)
                    handled = True
                elif any(w in cmd_lower for w in ["close","quit","kill"]):
                    app = cmd_lower.replace("close","").replace("quit","").strip()
                    print_success(os_t.close_app(app))
                    handled = True
                    
            elif intent == "MEDIA":
                if "pause" in cmd_lower or "play" in cmd_lower: print_success(media.play_pause())
                elif "next" in cmd_lower or "skip" in cmd_lower: print_success(media.next())
                elif "prev" in cmd_lower or "back" in cmd_lower: print_success(media.prev())
                elif "volume up" in cmd_lower: print_success(media.volume_up())
                elif "volume down" in cmd_lower: print_success(media.volume_down())
                elif "mute" in cmd_lower: print_success(media.mute())
                handled = True
                
            elif intent == "BROWSER":
                if "youtube" in cmd_lower:
                    # Clean the query so "search bbs on youtube" becomes just "bbs"
                    q = cmd_lower.replace("search","").replace("on youtube","").replace("youtube","").replace("open","").replace("for", "").strip()
                    url = f"https://youtube.com/results?search_query={q.replace(' ','+')}" if q else "https://youtube.com"
                    webbrowser.open(url)
                    print_success(f"Searching YouTube for: {q}" if q else "Opened YouTube")
                elif "google" in cmd_lower or "search" in cmd_lower:
                    q = cmd_lower.replace("google","").replace("search","").replace("for","").strip()
                    webbrowser.open(f"https://google.com/search?q={q.replace(' ','+')}")
                    print_success(f"Searching Google for: {q}")
                handled = True
                
            elif intent == "MULTI_STEP":
                steps = plan.plan(user_input, ctx)
                print_plan(steps)
                for step in steps:
                    if step.get("blocked"):
                        print_blocked(step.get("reason",""))
                        continue
                    action = str(step.get("action", "")).upper()
                    target = str(step.get("command", ""))
                    # FIX: Safely grab 'step' and 'desc' so it never throws a KeyError
                    print_action(f"Step {step.get('step', '?')}", step.get("description", step.get("desc", "Executing...")))
                    
                    if action == "OS_ACTION": print_success(os_t.open_app(target))
                    elif action == "BROWSER":
                        url = target.replace("navigate:", "").strip()
                        if not url.startswith("http"): url = "https://" + url
                        webbrowser.open(url)
                        print_success(f"Navigated to {url}")
                    elif action == "TYPE":
                        inp.type(target)
                        print_success("Typed text.")
                    elif action == "HOTKEY":
                        keys = target.split("+")
                        inp.press(*keys)
                        print_success(f"Pressed {target}")
                    elif action == "WAIT":
                        time.sleep(int(target) if str(target).isdigit() else 2)
                        print_success("Waited.")
                    time.sleep(0.5)
                handled = True
                
            elif intent == "SCREEN":
                if "focus" in cmd_lower:
                    app = cmd_lower.replace("focus","").replace("on","").strip()
                    ok = focus.focus_app(app)
                    print_success(f"Focused: {app}" if ok else f"Not found: {app}")
                else:
                    console.print(screen.ocr()[:400])
                handled = True
                
            if not handled:
                # LLM conversation (Only triggers if it's an actual question or chat)
                print_response("")
                full_ctx = (ctx + "\n" + mem.context_summary())
                r = think(user_input, hist, full_ctx)
                mem.log(user_input, r, intent)
                
            hist.append({"role":"user", "content":user_input})
            hist.append({"role":"assistant", "content": "done" if handled else "responded"})
            if len(hist) > 20: hist = hist[-20:]
            
        except KeyboardInterrupt:
            console.print("\n[cyan]Ctrl+C — type exit to quit[/cyan]")
        except Exception as e:
            print_error(f"Error: {e}")
            import traceback; traceback.print_exc()

def run_web():
    from interface.web_ui.server import run_server
    print("\n[Noisy Heart] Starting JARVIS UI...")
    print("[Noisy Heart] Open: http://127.0.0.1:5000\n")
    threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    run_server()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ui", choices=["terminal", "web"], default="terminal", help="Interface mode")
    args = parser.parse_args()
    if args.ui == "terminal":
        run_terminal()
    else:
        run_web()