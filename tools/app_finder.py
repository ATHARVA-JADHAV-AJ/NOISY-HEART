import os
import json
import shutil
import subprocess
import platform
import glob
import time
from fuzzywuzzy import fuzz, process
from config import APP_ALIASES, APP_CACHE


class AppFinder:
    """
    Robust cross-platform app discovery with fuzzy matching.
    Scans the system ONCE and caches results.
    Subsequent lookups are instant.
    """

    def __init__(self):
        self.system   = platform.system()
        self.app_map  = {}      # name → launch command
        self._load_or_scan()

    # ── Cache management ───────────────────────────────

    def _load_or_scan(self):
        """Load from cache if fresh (<24h), else rescan."""
        os.makedirs(os.path.dirname(APP_CACHE), exist_ok=True)

        if os.path.exists(APP_CACHE):
            age = time.time() - os.path.getmtime(APP_CACHE)
            if age < 86400:          # 24 hours
                with open(APP_CACHE) as f:
                    self.app_map = json.load(f)
                print(f"[AppFinder] Loaded {len(self.app_map)} apps from cache.")
                return

        print("[AppFinder] Scanning system for installed apps...")
        self._scan()
        self._save_cache()
        print(f"[AppFinder] Found {len(self.app_map)} apps.")

    def _save_cache(self):
        with open(APP_CACHE, "w") as f:
            json.dump(self.app_map, f, indent=2)

    def rescan(self):
        """Force rescan — call this if user installs new apps."""
        self.app_map = {}
        self._scan()
        self._save_cache()

    # ── Platform scanners ──────────────────────────────

    def _scan(self):
        if self.system == "Linux":
            self._scan_linux()
        elif self.system == "Darwin":
            self._scan_macos()
        elif self.system == "Windows":
            self._scan_windows()

        # Add aliases on top of discovered apps
        for alias, commands in APP_ALIASES.items():
            for cmd in commands:
                if cmd.startswith("__web__:"):
                    self.app_map[alias.lower()] = cmd
                    break
                if shutil.which(cmd):
                    self.app_map[alias.lower()] = cmd
                    break

    def _scan_linux(self):
        """Parse all .desktop files on Linux."""
        desktop_dirs = [
            "/usr/share/applications",
            "/usr/local/share/applications",
            os.path.expanduser("~/.local/share/applications"),
            "/var/lib/snapd/desktop/applications",   # Snap apps
            "/var/lib/flatpak/exports/share/applications",  # Flatpak
        ]

        for d in desktop_dirs:
            if not os.path.isdir(d):
                continue
            for filepath in glob.glob(os.path.join(d, "*.desktop")):
                name, cmd = self._parse_desktop_file(filepath)
                if name and cmd:
                    self.app_map[name.lower()] = cmd
                    # Also index without common suffixes
                    clean = (name.lower()
                             .replace(" (", "").replace(")", "")
                             .strip())
                    self.app_map[clean] = cmd

        # Also index anything in PATH
        path_dirs = os.environ.get("PATH", "").split(":")
        for d in path_dirs:
            if not os.path.isdir(d):
                continue
            try:
                for binary in os.listdir(d):
                    full = os.path.join(d, binary)
                    if os.access(full, os.X_OK) and \
                       os.path.isfile(full):
                        self.app_map[binary.lower()] = binary
            except PermissionError:
                continue

    def _parse_desktop_file(self, filepath: str) -> tuple:
        """Extract Name and Exec from a .desktop file."""
        name = None
        exec_cmd = None
        nodisplay = False

        try:
            with open(filepath, "r",
                      encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("Name=") and name is None:
                        name = line[5:].strip()
                    elif line.startswith("Exec=") and exec_cmd is None:
                        cmd = line[5:].strip()
                        # Remove field codes like %U %F %i etc.
                        for code in ["%U", "%u", "%F", "%f",
                                     "%i", "%c", "%k", "%d",
                                     "%D", "%n", "%N", "%v", "%m"]:
                            cmd = cmd.replace(code, "")
                        exec_cmd = cmd.strip()
                    elif line == "NoDisplay=true":
                        nodisplay = True
        except Exception:
            pass

        if nodisplay:
            return (None, None)

        return (name, exec_cmd)

    def _scan_macos(self):
        """Scan /Applications and ~/Applications on macOS."""
        for apps_dir in ["/Applications",
                         os.path.expanduser("~/Applications")]:
            if not os.path.isdir(apps_dir):
                continue
            for app in os.listdir(apps_dir):
                if app.endswith(".app"):
                    name = app[:-4]   # strip .app
                    self.app_map[name.lower()] = \
                        f"open {os.path.join(apps_dir, app)}"

    def _scan_windows(self):
        """Scan Windows registry and Start Menu."""
        import winreg

        # Registry paths for installed apps
        reg_paths = [
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows"
            r"\CurrentVersion\App Paths",
        ]

        for reg_path in reg_paths:
            try:
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE, reg_path
                )
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, i)
                        subkey = winreg.OpenKey(key, subkey_name)
                        try:
                            val, _ = winreg.QueryValueEx(subkey, "")
                            name = subkey_name.replace(".exe", "")
                            self.app_map[name.lower()] = val
                        except Exception:
                            pass
                        i += 1
                    except OSError:
                        break
            except Exception:
                pass

        # Scan Start Menu shortcuts
        start_dirs = [
            os.path.join(
                os.environ.get("APPDATA", ""),
                "Microsoft\\Windows\\Start Menu\\Programs"
            ),
            "C:\\ProgramData\\Microsoft\\Windows"
            "\\Start Menu\\Programs",
        ]
        for base in start_dirs:
            for root, dirs, files in os.walk(base):
                for fname in files:
                    if fname.endswith(".lnk"):
                        name = fname[:-4].lower()
                        self.app_map[name] = \
                            os.path.join(root, fname)

    # ── Lookup & Launch ────────────────────────────────

    def find(self, query: str) -> tuple:
        """
        Find app by name with fuzzy matching.
        Returns (app_name, launch_command) or (None, None).
        """
        q = query.lower().strip()

        # 1. Exact match in aliases
        if q in APP_ALIASES:
            for cmd in APP_ALIASES[q]:
                if cmd.startswith("__web__:"):
                    return (q, cmd)
                if shutil.which(cmd.split()[0]):
                    return (q, cmd)

        # 2. Exact match in scanned apps
        if q in self.app_map:
            return (q, self.app_map[q])

        # 3. Fuzzy match against all known names
        if self.app_map:
            match, score = process.extractOne(
                q,
                list(self.app_map.keys()),
                scorer=fuzz.partial_ratio
            )
            if score >= 70:
                return (match, self.app_map[match])

        # 4. shutil.which fallback
        if shutil.which(q):
            return (q, q)

        return (None, None)

    def launch(self, query: str) -> tuple:
        """Find and launch app with aggressive native Windows matching."""
        q_clean = query.lower().replace("app", "").strip()
        
        # 1. NATIVE WINDOWS OVERRIDE (Instant Launch)
        if self.system == "Windows":
            natives = {
                "instagram": "instagram:", "whatsapp": "whatsapp:",
                "calculator": "calc.exe", "calc": "calc.exe",
                "notepad": "notepad.exe", "cmd": "cmd.exe",
                "chrome": "chrome.exe", "edge": "msedge.exe",
                "settings": "ms-settings:"
            }
            for key, uri in natives.items():
                if key in q_clean:
                    try:
                        os.startfile(uri)
                        return (True, f"Launched {key} natively")
                    except: pass

        # 2. Standard Lookup
        name, cmd = self.find(q_clean)
        
        # 3. Fallback OS Start
        if not cmd and self.system == "Windows":
            try:
                os.system(f"start {q_clean}")
                return (True, f"Forced Windows start for {q_clean}")
            except: pass
            return (False, f"Could not find '{query}'. Try: rescan")

        # Web app launch
        if cmd and cmd.startswith("__web__:"):
            url = cmd.replace("__web__:", "")
            import webbrowser
            webbrowser.open(url)
            return (True, f"Opened {url}")

        # Desktop app launch
        try:
            subprocess.Popen(
                cmd, shell=True,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True
            )
            return (True, f"Launched {name or query}")
        except Exception as e:
            return (False, f"Launch error: {e}")
            return (True, f"Launched {name or query}")
        except Exception as e:
            return (False, f"Launch error: {e}")

    def list_all(self) -> list:
        return sorted(self.app_map.keys())