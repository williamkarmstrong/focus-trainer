import numpy as np
from scipy.signal import bessel, butter, group_delay, sos2tf, sosfreqz
from focus.iir.design import FS, LOWPASS
from focus.iir.iir import IIRChain
from focus.realtime.detector import ACCEL_LOWPASS

MAINS_UV = 137.6  # raw 50Hz peak, from drift.py

FILTERS = [("Butterworth 10 Hz", LOWPASS),
           ("Butterworth 20 Hz", butter(4, 20, fs=FS, output="sos")),
           ("Bessel 10 Hz", bessel(4, 10, fs=FS, output="sos", norm="mag"))]

for name, sos in FILTERS:
    chain = IIRChain(sos)
    step = [chain.filter(1.0) for _ in range(2 * FS)]
    _, delay = group_delay(sos2tf(sos), w=[1], fs=FS)  # in samples
    _, h = sosfreqz(sos, worN=[50], fs=FS)
    print(f"{name}: overshoot {100 * (max(step) - 1):.1f}%, "
          f"group delay at 1 Hz {delay[0] / FS * 1000:.1f} ms, "
          f"50 Hz {20 * np.log10(abs(h[0])):.1f} dB, mains left {MAINS_UV * abs(h[0]):.2f} uV")

# Accelerometer lowpass
_, h = sosfreqz(ACCEL_LOWPASS, worN=[1, 10], fs=FS)
_, delay = group_delay(sos2tf(ACCEL_LOWPASS), w=[0.01], fs=FS)  # tilt is slow, so near DC
print(f"Accelerometer 2 Hz: 1 Hz {20 * np.log10(abs(h[0])):.1f} dB, "
      f"10 Hz {20 * np.log10(abs(h[1])):.1f} dB, "
      f"group delay {delay[0] / FS * 1000:.1f} ms")
