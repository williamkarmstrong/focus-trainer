"""
Driver attention monitor. Works one sample at a time.

Eyes closed    a large upward step in vertical EOG with no blink or return
Looking down   a large downward step with no return
Head tilted    the accelerometer's gravity direction moves away from "straight"
"""
from collections import deque
import numpy as np
from scipy.signal import butter
from focus.iir.design import FS, HIGHPASS, LOWPASS
from focus.iir.iir import IIRChain

SETTLE_S = 5            # filters settle
CALIBRATE_S = 5         # sit with your head straight, blinking normally
GAP_S = 0.5             # a jump in time this large restarts the filters

EDGE_S = 0.2            # a fast eye movement is measured over this time
EDGE_UV = 150           # smallest change that counts as an edge
STEP_UV = 300           # an edge this large can mean closing or looking down
RETURN_FRACTION = 0.5   # an opposite edge this big, relative to the first, undoes it
BLINK_MAX_S = 0.8       # up then down within this time is a blink
CLOSED_AFTER_S = 1.5
DOWN_AFTER_S = 2.0
HOLD_MAX_S = 20         # give up waiting for a return after this long

TILT_ON_DEG, TILT_ON_S = 20, 1.0     # head must be this far off, this long
TILT_OFF_DEG = 12                    # and come back inside this to clear
ACCEL_LOWPASS = butter(2, 2, fs=FS, output="sos")

ALARMS = ("EYES CLOSED", "LOOKING DOWN", "HEAD NOT STRAIGHT")


class DriverMonitor:
    def __init__(self):
        self.reference = None    # gravity direction with the head straight
        self.state = "SETTLING"
        self.y = 0.0             # filtered EOG in uV, for plotting
        self.tilt = None         # degrees from straight
        self.blink_count = 0
        self._straight = []
        self._calibrated_for = 0
        self._last_t = None
        self._restart()

    def _restart(self):
        if not self.calibrated:      # a half-finished calibration starts again
            self._calibrated_for = 0
            self._straight = []
        self._offset = None
        self._ready_at = None
        self._display = IIRChain(np.vstack([LOWPASS, HIGHPASS]))
        self._smooth = IIRChain(LOWPASS)
        self._recent = deque(maxlen=int(EDGE_S * FS) + 1)
        self._accel = None
        self._edge = None        # [sign, start time, start value]
        self._up = None          # last upward edge: (time, size)
        self._closing = None     # upward step not yet undone: (time, size)
        self._lowering = None    # downward step not yet undone: (time, size)
        self._tilt_since = None
        self._tilted = False

    @property
    def calibrated(self):
        return self._calibrated_for >= CALIBRATE_S * FS

    def update(self, t, volts, accel):
        """Takes one sample and returns the state."""
        if self._last_t is not None and not 0 < t - self._last_t < GAP_S:
            self._restart()
        self._last_t = t
        if self._offset is None:
            self._offset = volts
            self._ready_at = t + (SETTLE_S if not self.calibrated else 3)
        uv = (volts - self._offset) * 1e6
        self.y = self._display.filter(uv)
        self._recent.append(self._smooth.filter(uv))
        gravity = self._gravity(accel)

        if t < self._ready_at:
            self.state = "SETTLING"
            return self.state
        if not self.calibrated:
            self._calibrate(gravity)
            self.state = "CALIBRATING"
            return self.state

        self._find_edges(t)
        self._check_head(t, gravity)
        self.state = self._decide(t)
        return self.state

    def _gravity(self, accel):
        accel = np.asarray(accel, float)
        if np.linalg.norm(accel) < 0.5:      # no accelerometer data
            return None
        if self._accel is None:
            self._accel = (accel, [IIRChain(ACCEL_LOWPASS) for _ in range(3)])
        start, chains = self._accel
        return start + np.array([c.filter(v) for c, v in zip(chains, accel - start)])

    def _calibrate(self, gravity):
        self._calibrated_for += 1
        if gravity is not None:
            self._straight.append(gravity)
        if self.calibrated and self._straight:
            mean = np.mean(self._straight, axis=0)
            self.reference = mean / np.linalg.norm(mean)

    def _find_edges(self, t):
        if len(self._recent) < self._recent.maxlen:
            return
        change = self._recent[-1] - self._recent[0]
        if self._edge is None:
            if abs(change) > EDGE_UV:
                self._edge = [np.sign(change), t - EDGE_S, self._recent[0]]
        elif change * self._edge[0] < EDGE_UV / 2:
            sign, start, value = self._edge
            self._edge = None
            self._on_edge(sign, start, abs(self._recent[-1] - value))

    def _on_edge(self, sign, t, size):
        if sign > 0:
            self._up = (t, size)
            if self._lowering and size >= RETURN_FRACTION * self._lowering[1]:
                self._lowering = None                       # eyes came back up
            elif size >= STEP_UV and not self._closing:
                self._closing = (t, size)
            return
        if self._up and t - self._up[0] <= BLINK_MAX_S and size >= RETURN_FRACTION * self._up[1]:
            # a blink: the eyes must be open
            self.blink_count += 1
            self._up = self._closing = None
        elif self._closing and size >= RETURN_FRACTION * self._closing[1]:
            self._closing = None                            # reopened
        elif size >= STEP_UV and not self._lowering:
            self._lowering = (t, size)

    def _check_head(self, t, gravity):
        if gravity is None or self.reference is None:
            self.tilt, self._tilted = None, False
            return
        cosine = np.dot(gravity, self.reference) / np.linalg.norm(gravity)
        self.tilt = float(np.degrees(np.arccos(np.clip(cosine, -1, 1))))
        if self.tilt > TILT_ON_DEG:
            if self._tilt_since is None:
                self._tilt_since = t
            self._tilted = self._tilted or t - self._tilt_since >= TILT_ON_S
        elif self.tilt < TILT_OFF_DEG:
            self._tilt_since, self._tilted = None, False

    def _decide(self, t):
        if self._closing and t - self._closing[0] > HOLD_MAX_S:
            self._closing = None
        if self._lowering and t - self._lowering[0] > HOLD_MAX_S:
            self._lowering = None
        if self._tilted:
            return "HEAD NOT STRAIGHT"
        if self._closing and t - self._closing[0] >= CLOSED_AFTER_S:
            return "EYES CLOSED"
        if self._lowering and t - self._lowering[0] >= DOWN_AFTER_S:
            return "LOOKING DOWN"
        return "ALERT"
