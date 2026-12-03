from focus.iir.iir import IIRChain
from focus.iir.design import FS, LOWPASS, HIGHPASS
import numpy as np
from time import perf_counter, sleep

RATE_LIMIT = 5  # s between warnings
SLOW_DELAY = 0.005  # s, --slow stress test: longer than the 4 ms budget

class Pipeline:
    def __init__(self, slow=False):
        self.slow = slow
        self.chain = IIRChain(np.vstack([LOWPASS, HIGHPASS]))
        self.filtered = 0
        self.last_warning = float("-inf")  # first slow sample always warns
        self.durations = []

    def handle_sample(self, t, ch1, ch2):
        start = perf_counter()
        eog_uv = ch1 * 1e6
        self.filtered = self.chain.filter(eog_uv)
        if self.slow:
            sleep(SLOW_DELAY)  # inside the timed part, so the check sees it
        end = perf_counter()
        diff = end - start
        self.durations.append(diff)
        if diff > 1 / FS and end - self.last_warning > RATE_LIMIT:
            print(f"Warning: sample took {diff * 1000:.2f} ms, budget {1000 / FS:.1f} ms")
            self.last_warning = end
        return self.filtered
