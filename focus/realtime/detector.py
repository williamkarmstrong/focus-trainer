"""
Focus detector for vertical EOG on channel 1. Works one sample at a time.
It flags "procrastinating" when the eyes move much more than during your own focused baseline.
Blinks are not counted as movement.
"""
from collections import deque
import numpy as np
from focus.iir.design import FS, HIGHPASS, LOWPASS
from focus.iir.iir import IIRChain

SETTLE_S = 30           # ignored while electrodes and filter settle
BASELINE_S = 60         # focused work used as your reference
WINDOW_S = 5            # how far back the detector looks
ACTIVE_UV = 100         # filtered level counted as "eyes busy"
ACTIVITY_RATIO = 2.0    # busy time compared with your baseline
ACTIVITY_MIN = 0.05     # and at least this fraction of the window
BLINK_UV = 150          # a short upward pulse above this is a blink
BLINK_MAX_S = 0.5
BLINK_QUIET_S = 0.5     # no large downward swing just before a real blink
BLINK_TAIL_S = 0.7      # ignored after a blink while the filter swings back
HOLD_BACK_S = 0.75      # delay that lets a blink be removed before it is counted
RELEASE_S = 1           # calm this long before going back to locked in
ALERT_AFTER_S = 3       # procrastinating this long before the sound plays
REPEAT_S = 12           # play it again if still procrastinating
BAD_UV = 1500           # larger than this is treated as a bad signal
GAP_S = 0.5             # a jump in time this large restarts the filter


class Detector:
    def __init__(self):
        self.baseline = None     # busy fraction while focused
        self.blinks = deque()    # times of recent blinks
        self.state, self.reason = "SETTLING", ""
        self.y = 0.0             # latest filtered value in uV
        self._base_busy = 0
        self._base_count = 0
        self._last_t = None
        self._restart()

    def _restart(self):
        """Fresh filter, used at the start and after a gap in the data."""
        self._chain = IIRChain(np.vstack([LOWPASS, HIGHPASS]))
        self._offset = None
        self._ready_at = None
        self._up_since = None
        self._bad_until = -1e9
        self._since = None       # start of the current procrastinating spell
        self._last_alert = -1e9
        self._last_over = -1e9   # last time activity was above the limit
        self._pending = deque()  # newest samples, not yet counted
        self._mute_until = -1e9
        self._last_down = -1e9   # last time of a large downward swing
        self._active = deque(maxlen=WINDOW_S * FS)
        self._busy = 0

    def update(self, t, volts):
        """Takes one sample. Returns True when the alert should sound."""
        if self._last_t is not None and not 0 < t - self._last_t < GAP_S:
            self._restart()
        self._last_t = t
        if self._offset is None:
            # removing the first value avoids a very long high-pass start-up swing
            self._offset = volts
            self._ready_at = t + SETTLE_S
        self.y = self._chain.filter((volts - self._offset) * 1e6)

        if t < self._ready_at:
            self.state, self.reason = "SETTLING", ""
            return False
        if abs(self.y) > BAD_UV:
            self._bad_until = t + 2
        if t < self._bad_until:
            self.state, self.reason, self._since = "SIGNAL LOST", "signal too large", None
            return False

        self._pending.append(t >= self._mute_until and abs(self.y) > ACTIVE_UV)
        self._find_blinks(t)
        if len(self._pending) <= HOLD_BACK_S * FS:
            return False
        busy = self._pending.popleft()
        if len(self._active) == self._active.maxlen:
            self._busy -= self._active[0]
        self._active.append(busy)
        self._busy += busy

        if self.baseline is None:
            self._base_busy += busy
            self._base_count += 1
            self.state, self.reason = "CALIBRATING", ""
            if self._base_count >= BASELINE_S * FS:
                self.baseline = self._base_busy / self._base_count
            return False
        return self._decide(t)

    def _find_blinks(self, t):
        if self.y < -BLINK_UV:
            self._last_down = t
        if self._up_since is None:
            if self.y > BLINK_UV:
                self._up_since = t
                self._after_down = t - self._last_down < BLINK_QUIET_S
        elif self.y < BLINK_UV:
            if t - self._up_since <= BLINK_MAX_S and not self._after_down:
                self.blinks.append(t)
                self._pending = deque([False] * len(self._pending))
                self._mute_until = t + BLINK_TAIL_S
            self._up_since = None
        while self.blinks and t - self.blinks[0] > WINDOW_S:
            self.blinks.popleft()

    def activity(self):
        """Fraction of the recent window in which the eyes were busy."""
        return self._busy / len(self._active) if self._active else 0.0

    def limit(self):
        """Activity above this counts as procrastinating."""
        return max(ACTIVITY_RATIO * self.baseline, ACTIVITY_MIN)

    def _decide(self, t):
        if self.activity() > self.limit():
            self._last_over = t
        elif self._since is None or t - self._last_over >= RELEASE_S:
            self.state, self.reason, self._since = "LOCKED IN", "", None
            return False
        self.state, self.reason = "PROCRASTINATING", "much more eye movement"
        if self._since is None:
            self._since, self._last_alert = t, -1e9
        if t - self._since < ALERT_AFTER_S or t - self._last_alert < REPEAT_S:
            return False
        self._last_alert = t
        return True
