import os
import shutil
import glob
from core.safety import SafetyGuard


class FileTools:
    def __init__(self):
        self.safety = SafetyGuard()

    def read(self, path: str) -> str:
        try:
            with open(os.path.expanduser(path)) as f:
                return f.read()
        except Exception as e:
            return f"[Read Error] {e}"

    def write(self, path: str, content: str) -> str:
        try:
            path = os.path.expanduser(path)
            os.makedirs(os.path.dirname(path)
                        or ".", exist_ok=True)
            with open(path, "w") as f:
                f.write(content)
            return f"Written: {path}"
        except Exception as e:
            return f"[Write Error] {e}"

    def search(self, pattern: str,
               root: str = "~") -> list:
        root = os.path.expanduser(root)
        matches = glob.glob(
            os.path.join(root, "**", pattern),
            recursive=True
        )
        return matches[:50]   # Cap at 50

    def move(self, src: str, dst: str) -> str:
        if not self.safety.is_safe_path(src):
            return f"[BLOCKED] Protected path: {src}"
        try:
            shutil.move(
                os.path.expanduser(src),
                os.path.expanduser(dst)
            )
            return f"Moved {src} → {dst}"
        except Exception as e:
            return f"[Move Error] {e}"

    def create_folder(self, path: str) -> str:
        try:
            os.makedirs(os.path.expanduser(path),
                        exist_ok=True)
            return f"Created folder: {path}"
        except Exception as e:
            return f"[Folder Error] {e}"

    def list_dir(self, path: str = "~") -> list:
        try:
            p = os.path.expanduser(path)
            return os.listdir(p)
        except Exception as e:
            return [f"[Error] {e}"]