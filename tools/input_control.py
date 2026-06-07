import pyautogui
import pyperclip
import time

pyautogui.FAILSAFE = True
pyautogui.PAUSE    = 0.04


class InputController:

    # ── Mouse ──────────────────────────────────────────
    def click(self, x=None, y=None, btn="left", n=1):
        if x is not None and y is not None:
            pyautogui.click(x, y, button=btn, clicks=n)
        else:
            pyautogui.click(button=btn, clicks=n)

    def move(self, x, y, dur=0.25):
        pyautogui.moveTo(x, y, duration=dur)

    def scroll(self, direction="down", amount=3):
        pyautogui.scroll(-amount if direction == "down"
                         else amount)

    def drag(self, x1, y1, x2, y2, dur=0.4):
        pyautogui.mouseDown(x1, y1)
        pyautogui.moveTo(x2, y2, duration=dur)
        pyautogui.mouseUp()

    def position(self):
        return pyautogui.position()

    def screen_size(self):
        return pyautogui.size()

    # ── Keyboard ───────────────────────────────────────
    def type(self, text: str, fast: bool = True):
        if fast:
            # Clipboard paste = handles unicode/special chars
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
        else:
            pyautogui.typewrite(text, interval=0.03)

    def press(self, *keys):
        if len(keys) == 1:
            pyautogui.press(keys[0])
        else:
            pyautogui.hotkey(*keys)

    def hold(self, key, dur=0.1):
        pyautogui.keyDown(key)
        time.sleep(dur)
        pyautogui.keyUp(key)

    # ── Media keys ─────────────────────────────────────
    def play_pause(self):   pyautogui.press("playpause")
    def next_track(self):   pyautogui.press("nexttrack")
    def prev_track(self):   pyautogui.press("prevtrack")
    def vol_up(self, n=5):  [pyautogui.press("volumeup")
                             for _ in range(n)]
    def vol_down(self, n=5):[pyautogui.press("volumedown")
                             for _ in range(n)]
    def mute(self):         pyautogui.press("volumemute")

    # ── Screen ─────────────────────────────────────────
    def screenshot(self, region=None):
        return pyautogui.screenshot(region=region)