"""The real arm over USB (firmware/arm/arm.ino). The servos never say where they are: this only knows what it asked for."""
import time

import numpy as np
import serial


class RealArm:
    def __init__(self, port="/dev/ttyUSB0"):
        self.line = serial.Serial(port, 115200, timeout=4)
        hello = self.line.readline().decode(errors="replace").strip()  # it says hello after a restart
        if not hello.startswith("arm"):
            hello = self.ask("?")
        if not hello.startswith("arm ready"):
            raise RuntimeError(f"The Nano says {hello!r}. It should say 'arm ready ...'")
        self.asked = np.radians(np.array(hello.split()[2:9], float) / 10)  # tenths of a degree

    def ask(self, command):
        self.line.write((command + "\n").encode())
        return self.line.readline().decode(errors="replace").strip()

    def on(self):
        """The servos snap to the last pose. Hold the arm."""
        if self.ask("1") != "ok":
            raise RuntimeError("The Nano didn't switch the servos on")

    def off(self):
        self.ask("0")

    def go(self, q, seconds=1.5):
        """Glide there. `q` is 7 angles in radians."""
        start = self.asked.copy()
        steps = max(1, int(seconds * 50))
        for k in range(1, steps + 1):
            part = 0.5 - 0.5 * np.cos(np.pi * k / steps)
            self.asked = start + (np.asarray(q) - start) * part
            tenths = np.round(np.degrees(self.asked) * 10).astype(int)
            self.line.write(("q " + " ".join(map(str, tenths)) + "\n").encode())
            time.sleep(0.02)

    def __enter__(self):
        self.on()
        return self

    def __exit__(self, *_):
        self.off()
        self.line.close()
