import subprocess
import platform
import pyautogui
import pytesseract
import pyperclip
from PIL import Image
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class ScreenReader:

    def active_window(self) -> str:
        sys = platform.system()
        try:
            if sys == "Linux":
                r = subprocess.run(
                    ["xdotool", "getactivewindow",
                     "getwindowname"],
                    capture_output=True,
                    text=True, timeout=3
                )
                return r.stdout.strip()
            elif sys == "Darwin":
                r = subprocess.run(
                    ["osascript", "-e",
                     'tell app "System Events" to get '
                     'name of first process whose '
                     'frontmost is true'],
                    capture_output=True, text=True
                )
                return r.stdout.strip()
        except Exception:
            pass
        return "unknown"

    def screenshot(self, region=None) -> Image.Image:
        return pyautogui.screenshot(region=region)

    def ocr(self, region=None) -> str:
        img  = self.screenshot(region=region)
        text = pytesseract.image_to_string(img)
        lines = [l.strip() for l in text.splitlines()
                 if len(l.strip()) > 2]
        return "\n".join(lines[:60])

    def clipboard(self) -> str:
        try:
            return pyperclip.paste()
        except Exception:
            return ""

    def build_context(self) -> str:
        win  = self.active_window()
        clip = self.clipboard()
        ocr  = self.ocr()
        return (
            f"Active window: {win}\n"
            f"Clipboard: {clip[:150] or 'empty'}\n"
            f"Screen text:\n{ocr[:600]}"
        )