import numpy as np
from scipy.signal import butter
from focus.iir.design import FS
from focus.iir.iir import IIRChain

SECONDS = 60

for fc in (0.05, 0.1, 1):
    chain = IIRChain(butter(4, fc, "highpass", fs=FS, output="sos"))
    y = np.array([chain.filter(1.0) for _ in range(SECONDS * FS)])  # step response
    tau = 1 / (2 * np.pi * fc)  # first-order estimate
    half = np.argmax(y < 0.5) / FS
    zero = np.argmax(y < 0) / FS
    settled = (np.flatnonzero(np.abs(y) > 0.01)[-1] + 1) / FS  # stays within 1% after this
    print(f"{fc} Hz: tau {tau:.2f} s, first order keeps {100 * np.exp(-1 / tau):.0f}% after 1 s --- "
          f"4th order halves at {half:.2f} s, crosses zero at {zero:.2f} s, "
          f"lowest {y.min():.2f}, settles to 1% at {settled:.1f} s")
 