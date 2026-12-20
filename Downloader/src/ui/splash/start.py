"""From the first picture to the open window. The window opens when the app is ready, not after a fixed time."""

from __future__ import annotations

import time
from collections.abc import Callable

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal

from src.ui.wavi.words import t

from .jobs import Job, warm_fonts
from .window import Splash

_TALK, _LIMIT = 1.5, 20.0  # Seconds: say what is going on; ask whether to go on waiting.
_FADE, _FADE_STILL = 200, 120


class Start(QObject):
    """`load` runs in the background and is given a function that names its stage. `build` makes the window."""

    finished = pyqtSignal(int)  # An exit code, when the app did not open.

    def __init__(self, splash: Splash, load: Callable, build: Callable, log):
        super().__init__()
        self.splash, self._build, self._log = splash, build, log
        self.window, self.limit = None, _LIMIT
        self._stage, self._asked, self._patience = "start.engine", False, 0.0
        self._fonts = Job(warm_fonts)
        self._load = Job(lambda: load(self._name_stage))
        self._clock = QTimer(self)
        self._clock.setTimerType(Qt.TimerType.PreciseTimer)
        self._clock.timeout.connect(self._tick)
        splash.closed.connect(self._give_up)

    def begin(self) -> None:
        self.splash.open()
        self.splash.repaint()
        self._patience = time.perf_counter()
        self._fonts.start()
        self._load.start()
        self._clock.start(16)

    def busy(self) -> bool:
        return self._load.is_alive() or self._fonts.is_alive()

    def _name_stage(self, key: str) -> None:
        self._stage = key

    def _tick(self) -> None:
        if self._load.error:
            self._fail(self._load.error)
        elif not self.busy():
            if self._asked:
                self._asked = False
                self.splash.say("")
            if self.splash.settle():
                self._open_window()
        elif time.perf_counter() - self._patience > self.limit and not self._asked:
            self._asked = True
            self.splash.say(t("start.slow"), ((t("start.wait"), self._wait), (t("start.close"), self.splash.close)))
        elif self.splash.age() > _TALK and not self._asked and not self._fonts.is_alive():
            self.splash.say(t(self._stage))
        if self._clock.isActive() and not self.splash.still:
            self.splash.update()

    def _wait(self) -> None:
        self._asked, self._patience = False, time.perf_counter()
        self.splash.say(t(self._stage))

    def _open_window(self) -> None:
        self._clock.stop()
        try:
            self.window = self._build()
        except Exception as error:  # noqa: BLE001 - whatever it is, the user must not be left with a picture.
            self._fail(error)
            return
        in_front = self.splash.isActiveWindow()
        self.window.setWindowOpacity(0)  # Painted once before anyone sees it: no white flash.
        self.window.show()
        self.window.repaint()
        if in_front:  # Someone who went on to another app keeps the keyboard there.
            self.window.activateWindow()
        self._cross_fade()

    def _cross_fade(self) -> None:
        self.splash.closed.disconnect(self._give_up)
        steps = _FADE_STILL if self.splash.still else _FADE
        begun = time.perf_counter()

        def step() -> None:
            part = min(1.0, (time.perf_counter() - begun) * 1000 / steps)
            self.window.setWindowOpacity(part)
            if part >= 1:
                timer.stop()
                self.splash.close()
                self.splash.deleteLater()

        timer = QTimer(self)
        timer.setTimerType(Qt.TimerType.PreciseTimer)
        timer.timeout.connect(step)
        timer.start(16)
        self.splash.fade(0, steps)

    def _fail(self, error: Exception) -> None:
        self._clock.stop()
        self._log.critical("The app could not open", exc_info=(type(error), error, error.__traceback__))
        self.splash.say(t("start.failed"), ((t("start.log"), self._open_log), (t("start.close"), self.splash.close)))

    def _open_log(self) -> None:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices

        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._log.logFile)))

    def _give_up(self) -> None:
        self._clock.stop()
        self.finished.emit(1 if self._load.error else 0)
