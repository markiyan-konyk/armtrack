"""Watches the temperature while something trains.

Asks the driver directly. Starting nvidia-smi from here can hang forever: the loading processes may inherit its open pipes."""
import ctypes
import threading
import time
from pathlib import Path

GPU, CPU, SECONDS = 83, 95, 60  # hotter than this for a minute: stop
COOL_GPU, COOL_CPU = 65, 75


_driver = None


def card():
    global _driver
    if _driver is None:
        _driver = ctypes.CDLL("libnvidia-ml.so.1")
        _driver.nvmlInit_v2()
    which, t = ctypes.c_void_p(), ctypes.c_uint()
    if _driver.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(which)) or _driver.nvmlDeviceGetTemperature(which, 0, ctypes.byref(t)):
        raise OSError("the driver doesn't answer")
    return float(t.value)


def now():
    """(graphics card, processor) in °C. None if it can't be read."""
    try:
        gpu = card()
    except (OSError, AttributeError):
        gpu = None
    try:
        cpu = max((int((z / "temp").read_text()) / 1000 for z in Path("/sys/class/thermal").glob("thermal_zone*") if (z / "type").read_text().strip() == "x86_pkg_temp"), default=None)
    except (OSError, ValueError):
        cpu = None
    return gpu, cpu


class Watch:
    """`hot` becomes true when a limit was passed in every look of the last minute."""
    def __init__(self, look=now, every=5):
        self.look, self.every, self.since, self.hot, self.last, self.highest, self.seen = look, every, None, False, (None, None), [0, 0], time.time()
        threading.Thread(target=self.run, daemon=True).start()

    def step(self, t):
        gpu, cpu = self.last = self.look()
        self.highest = [max(a, b or 0) for a, b in zip(self.highest, self.last)]
        if (gpu or 0) > GPU or (cpu or 0) > CPU:
            self.since = self.since if self.since is not None else t
            self.hot = self.hot or t - self.since >= SECONDS
        else:
            self.since = None
        if None not in self.last:
            self.seen = t

    def blind(self):
        """No temperature for a minute."""
        return time.time() - self.seen > SECONDS

    def run(self):
        while True:
            self.step(time.time())
            time.sleep(self.every)

    def cool_down(self, enough=lambda: False):
        """Wait until both are cool again, or until `enough`."""
        while not enough() and ((self.last[0] or 0) > COOL_GPU or (self.last[1] or 0) > COOL_CPU):
            time.sleep(self.every)
        self.hot, self.since = False, None
