import os
from config import BLOCKED_PATTERNS, PROTECTED_PATHS


class SafetyGuard:
    CONFIRMABLE = [
        "rm ", "delete", "remove", "uninstall",
        "format", "overwrite", "kill", "terminate"
    ]

    @staticmethod
    def check(command: str) -> tuple:
        """
        Returns ("SAFE"|"CONFIRM"|"BLOCKED", reason)
        """
        cmd = command.lower().strip()

        for pattern in BLOCKED_PATTERNS:
            if pattern.lower() in cmd:
                return ("BLOCKED",
                        f"Pattern '{pattern}' is permanently blocked.")

        for path in PROTECTED_PATHS:
            if path.lower() in cmd:
                return ("BLOCKED",
                        f"Operation on protected path '{path}' blocked.")

        for word in SafetyGuard.CONFIRMABLE:
            if word in cmd:
                return ("CONFIRM",
                        "This action modifies or removes data. Confirm?")

        return ("SAFE", "")

    @staticmethod
    def is_safe_path(path: str) -> bool:
        abs_p = os.path.abspath(path)
        for p in PROTECTED_PATHS:
            if abs_p.startswith(os.path.abspath(p)):
                return False
        return True