import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ── AI Model ───────────────────────────────────────────
MODEL         = "mistral"
OLLAMA_URL    = "http://localhost:11434/api/generate"
MAX_HISTORY   = 20

# ── Paths ──────────────────────────────────────────────
# FORCE DATABASES TO NATIVE WINDOWS DRIVE TO PREVENT WSL LOCK ERRORS
WINDOWS_LOCAL_APP_DATA = os.path.join(os.environ.get("LOCALAPPDATA", "C:\\"), "NoisyHeart")
os.makedirs(WINDOWS_LOCAL_APP_DATA, exist_ok=True)

MEMORY_DB     = os.path.join(WINDOWS_LOCAL_APP_DATA, "noisy_heart.db")
APP_CACHE     = os.path.join(WINDOWS_LOCAL_APP_DATA, "app_cache.json")
VECTOR_DB     = os.path.join(WINDOWS_LOCAL_APP_DATA, "chroma")

# ── Voice ──────────────────────────────────────────────
VOICE_ENABLED = False
WAKE_WORD     = "hey noisy"
TTS_RATE      = 165
TTS_VOLUME    = 1.0

# ── UI ─────────────────────────────────────────────────
WEB_UI_PORT   = 5000
WEB_UI_HOST   = "127.0.0.1"

# ── Safety ─────────────────────────────────────────────
BLOCKED_PATTERNS = [
    "rm -rf /", "rm -rf ~", "mkfs", "dd if=",
    ":(){ :|:&};:", "sudo rm -rf",
    "format c:", "del /f /s /q c:\\",
    "shred", "wipefs --all",
]

PROTECTED_PATHS = [
    "/bin", "/sbin", "/usr/bin", "/boot",
    "/etc", "/sys", "/proc", "/dev",
    "C:\\Windows", "C:\\System32",
    os.path.expanduser("~/.ssh"),
]

# ── App aliases (natural name → possible commands) ─────
APP_ALIASES = {
    "chrome":      ["google-chrome", "chromium-browser",
                    "chromium", "chrome"],
    "firefox":     ["firefox"],
    "vscode":      ["code", "code-insiders"],
    "vs code":     ["code", "code-insiders"],
    "terminal":    ["gnome-terminal", "xterm",
                    "konsole", "xfce4-terminal"],
    "whatsapp":    ["whatsapp-nativefier", "whatsapp",
                    "__web__:https://web.whatsapp.com"],
    "youtube":     ["__web__:https://youtube.com"],
    "spotify":     ["spotify"],
    "discord":     ["discord", "Discord"],
    "telegram":    ["telegram-desktop", "telegram"],
    "files":       ["nautilus", "thunar", "nemo", "dolphin"],
    "settings":    ["gnome-control-center", "systemsettings5"],
    "calculator":  ["gnome-calculator", "kcalc", "galculator"],
    "notepad":     ["gedit", "kate", "mousepad", "xed"],
    "vlc":         ["vlc"],
    "gimp":        ["gimp"],
    "obs":         ["obs", "obs-studio"],
    "steam":       ["steam"],
    "zoom":        ["zoom", "zoom-client"],
}