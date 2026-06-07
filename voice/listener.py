import speech_recognition as sr
import threading
from config import WAKE_WORD


class Listener:
    def __init__(self):
        self.recognizer  = sr.Recognizer()
        self.microphone  = sr.Microphone()
        self.running     = False
        self._callback   = None

        # Calibrate noise level
        with self.microphone as src:
            self.recognizer.adjust_for_ambient_noise(
                src, duration=1
            )
        print("[Listener] Microphone calibrated.")

    def listen_once(self, timeout=5) -> str:
        """Listen for a single command. Returns text."""
        with self.microphone as src:
            try:
                audio = self.recognizer.listen(
                    src, timeout=timeout,
                    phrase_time_limit=10
                )
                text = self.recognizer.recognize_google(
                    audio
                )
                return text.lower().strip()
            except sr.WaitTimeoutError:
                return ""
            except sr.UnknownValueError:
                return ""
            except Exception as e:
                print(f"[STT Error] {e}")
                return ""

    def start_continuous(self, callback):
        """
        Background thread listening for wake word,
        then captures command.
        callback(text) called with each command.
        """
        self._callback = callback
        self.running   = True
        t = threading.Thread(
            target=self._loop, daemon=True
        )
        t.start()
        print(f"[Listener] Waiting for '{WAKE_WORD}'...")

    def _loop(self):
        while self.running:
            text = self.listen_once(timeout=10)
            if not text:
                continue

            if WAKE_WORD in text:
                # Strip wake word and send command
                cmd = text.replace(WAKE_WORD, "").strip()
                if not cmd:
                    # Listen for command after wake word
                    cmd = self.listen_once(timeout=6)
                if cmd and self._callback:
                    self._callback(cmd)

    def stop(self):
        self.running = False