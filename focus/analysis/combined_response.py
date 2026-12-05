import os
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import sosfreqz
from focus.iir.design import FS, LOWPASS, HIGHPASS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOS = np.vstack([LOWPASS, HIGHPASS])  # same order as pipeline.py and detector.py

np.set_printoptions(precision=9, suppress=True)
print("SOS rows [b0, b1, b2, a0, a1, a2]:")
print(SOS)

f = np.logspace(-3, np.log10(0.999 * FS / 2), 4000)  # log-spaced for the plot
_, h = sosfreqz(SOS, worN=f, fs=FS)
for freq in (0.1, 3.23, 10, 50):
    _, g = sosfreqz(SOS, worN=[freq], fs=FS)
    print(f"{freq} Hz: gain {abs(g[0]):.4f} ({20 * np.log10(abs(g[0])):.1f} dB)")

fig, (lin, db) = plt.subplots(2, 1, figsize=(6.3, 4.5))
lin.semilogx(f, np.abs(h))
lin.set_ylabel("Gain")
db.plot(f, 20 * np.log10(np.abs(h)))
db.set_ylabel("Gain (dB)")
db.set_xlim(0, FS / 2)
db.set_ylim(-120, 5)
for ax in (lin, db):
    ax.set_xlabel("Frequency (Hz)")
    ax.grid(alpha=0.3)
for x in (0.1, 10):
    lin.axvline(x, color="grey", linestyle="--", linewidth=0.8)
db.axvline(50, color="grey", linestyle="--", linewidth=0.8)
fig.tight_layout()
fig.savefig(os.path.join(ROOT, "plots", "combined_response.svg"))
plt.show()
