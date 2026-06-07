import subprocess
import platform
import time


class AppFocuser:

    def focus_app(self, name: str) -> bool:
        sys = platform.system()
        if sys == "Linux":
            return self._linux(name)
        elif sys == "Darwin":
            return self._macos(name)
        elif sys == "Windows":
            return self._windows(name)
        return False

    def _linux(self, name: str) -> bool:
        for flag in ["--name", "--class"]:
            try:
                r = subprocess.run(
                    ["xdotool", "search", flag, name],
                    capture_output=True, text=True
                )
                ids = r.stdout.strip().split()
                if ids:
                    subprocess.run(
                        ["xdotool", "windowactivate",
                         "--sync", ids[0]],
                        capture_output=True
                    )
                    time.sleep(0.3)
                    return True
            except Exception:
                pass
        return False

    def _macos(self, name: str) -> bool:
        try:
            subprocess.run([
                "osascript", "-e",
                f'tell application "{name}" to activate'
            ])
            return True
        except Exception:
            return False

    def _windows(self, name: str) -> bool:
        try:
            import win32gui, win32con
            wins = []

            def cb(h, r):
                if name.lower() in \
                   win32gui.GetWindowText(h).lower():
                    r.append(h)
            win32gui.EnumWindows(cb, wins)
            if wins:
                win32gui.ShowWindow(
                    wins[0], win32con.SW_RESTORE
                )
                win32gui.SetForegroundWindow(wins[0])
                return True
        except Exception:
            pass
        return False