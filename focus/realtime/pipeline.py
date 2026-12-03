from focus.iir.iir import IIRChain
from focus.iir.design import FS, LOWPASS, HIGHPASS
import numpy as np
from time import perf_counter

RATE_LIMIT = 5  # s between warnings

class Pipeline:
    def __init__(self):
        self.chain = IIRChain(np.vstack([LOWPASS, HIGHPASS]))
        self.filtered = 0
        self.last_warning = float("-inf")  # first slow sample always warns
        self.durations = []

    def handle_sample(self, t, ch1, ch2):
        start = perf_counter()
        eog_uv = ch1 * 1e6
        self.filtered = self.chain.filter(eog_uv)
        end = perf_counter()
        diff = end - start
        self.durations.append(diff)
        if diff > 1 / FS and end - self.last_warning > RATE_LIMIT:
            print(f"Warning: sample took {diff * 1000:.2f} ms, budget {1000 / FS:.1f} ms")
            self.last_warning = end
        return self.filtered
