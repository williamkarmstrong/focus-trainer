from focus.iir.iir import IIRChain
from focus.iir.design import LOWPASS, HIGHPASS
import numpy as np

class Pipeline:
    def __init__(self):
        self.chain = IIRChain(np.vstack([LOWPASS, HIGHPASS]))
        self.filtered = 0

    def handle_sample(self, t, ch1, ch2):
        eog_uv = ch1 * 1e6
        self.filtered = self.chain.filter(eog_uv)
        return self.filtered