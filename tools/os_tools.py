import subprocess
import platform
import psutil
import os
from core.safety import SafetyGuard
from tools.app_finder import AppFinder


class OSTools:
    def __init__(self):
        self.safety  = SafetyGuard()
        self.finder  = AppFinder()
        self.system  = platform.system()

    def open_app(self, name: str) -> str:
        success, msg = self.finder.launch(name)
        return msg

    def close_app(self, name: str) -> str:
        killed = []
        for p in psutil.process_iter(["name", "pid"]):
            try:
                if name.lower() in p.info["name"].lower():
                    p.terminate()
                    killed.append(p.info["name"])
            except (psutil.NoSuchProcess,
                    psutil.AccessDenied):
                pass
        return (f"Closed: {', '.join(killed)}"
                if killed else f"No process found: {name}")

    def run_shell(self, command: str,
                  confirm_fn=None) -> tuple:
        """
        Run a shell command safely.
        confirm_fn: callable that returns bool (for CONFIRM-level)
        """
        risk, reason = self.safety.check(command)

        if risk == "BLOCKED":
            return ("", f"[BLOCKED] {reason}")

        if risk == "CONFIRM":
            if confirm_fn:
                if not confirm_fn(reason):
                    return ("", "Cancelled by user.")
            else:
                return ("", f"[NEEDS CONFIRM] {reason}")

        try:
            result = subprocess.run(
                command, shell=True,
                capture_output=True,
                text=True, timeout=30
            )
            return (result.stdout.strip(),
                    result.stderr.strip())
        except subprocess.TimeoutExpired:
            return ("", "Timed out after 30s")
        except Exception as e:
            return ("", str(e))

    def system_info(self) -> dict:
        vm = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        return {
            "cpu":      f"{psutil.cpu_percent(1)}%",
            "ram_used": f"{vm.used / 1e9:.1f}GB",
            "ram_total":f"{vm.total / 1e9:.1f}GB",
            "ram_pct":  f"{vm.percent}%",
            "disk_free":f"{disk.free / 1e9:.1f}GB",
            "platform": platform.system(),
            "uptime":   self._uptime(),
        }

    def _uptime(self) -> str:
        import time
        seconds = time.time() - psutil.boot_time()
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        return f"{h}h {m}m"

    def set_volume(self, level: int) -> str:
        level = max(0, min(100, level))
        if self.system == "Linux":
            subprocess.run(
                ["pactl", "set-sink-volume",
                 "@DEFAULT_SINK@", f"{level}%"],
                capture_output=True
            )
        elif self.system == "Darwin":
            subprocess.run(
                ["osascript", "-e",
                 f"set volume output volume {level}"]
            )
        return f"Volume → {level}%"

    def running_apps(self) -> list:
        seen = set()
        for p in psutil.process_iter(["name"]):
            try:
                seen.add(p.info["name"])
            except Exception:
                pass
        return sorted(seen)