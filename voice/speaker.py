import pyttsx3
import threading
from config import TTS_RATE, TTS_VOLUME


class Speaker:
    def __init__(self):
        self._lock   = threading.Lock()
        self._engine = None
        self._init_engine()

    def _init_engine(self):
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate",   TTS_RATE)
            self._engine.setProperty("volume", TTS_VOLUME)
            # Pick a better voice if available
            voices = self._engine.getProperty("voices")
            for v in voices:
                if "english" in v.name.lower() or \
                   "david"   in v.name.lower() or \
                   "daniel"  in v.name.lower():
                    self._engine.setProperty("voice", v.id)
                    break
        except Exception as e:
            print(f"[TTS Init Error] {e}")
            self._engine = None

    def say(self, text: str, block: bool = False):
        if not self._engine:
            print(f"[TTS] {text}")
            return

        def _run():
            with self._lock:
                try:
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception:
                    pass

        if block:
            _run()
        else:
            threading.Thread(target=_run,
                             daemon=True).start()

    def stop(self):
        if self._engine:
            try:
                self._engine.stop()
            except Exception:
                pass