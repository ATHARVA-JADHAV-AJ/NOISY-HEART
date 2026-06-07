from tools.input_control import InputController
from perception.focus import AppFocuser


class MediaController:
    def __init__(self):
        self.inp    = InputController()
        self.focus  = AppFocuser()

    def _prep(self, app=None):
        if app:
            self.focus.focus_app(app)

    def play_pause(self, app=None):
        self._prep(app)
        self.inp.play_pause()
        return "Toggled play/pause"

    def next(self, app=None):
        self._prep(app)
        self.inp.next_track()
        return "Next track"

    def prev(self, app=None):
        self._prep(app)
        self.inp.prev_track()
        return "Previous track"

    def volume_up(self, n=5):
        self.inp.vol_up(n)
        return f"Volume ↑ {n} steps"

    def volume_down(self, n=5):
        self.inp.vol_down(n)
        return f"Volume ↓ {n} steps"

    def mute(self):
        self.inp.mute()
        return "Mute toggled"

    def seek_fwd(self, app=None):
        self._prep(app)
        self.inp.press("right")
        return "Seeked forward"

    def seek_back(self, app=None):
        self._prep(app)
        self.inp.press("left")
        return "Seeked backward"

    def fullscreen(self, app=None):
        self._prep(app)
        self.inp.press("f")
        return "Fullscreen toggled"
        