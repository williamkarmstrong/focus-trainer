"""
Per-sample processing time from a run of r_plot (saved to plots/durations.npy).
Run r_plot first, then: env/bin/python -m focus.analysis.timing
"""
import os
import numpy as np
import matplotlib.pyplot as plt
from focus.iir.design import FS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLOTS = os.path.join(ROOT, "plots")
BUDGET_US = 1e6 / FS  # 4000 µs at 250 Hz

d = np.load(os.path.join(PLOTS, "durations.npy")) * 1e6  # s to µs

print(f"samples: {len(d)}")
for name, value in [("mean", d.mean()), ("99th percentile", np.percentile(d, 99)), ("max", d.max())]:
    print(f"{name}: {value:.2f} µs = {100 * value / BUDGET_US:.3f} % of the {BUDGET_US:.0f} µs budget")

fig, ax = plt.subplots(figsize=(6.3, 3))
bins = np.logspace(np.log10(d.min()), np.log10(BUDGET_US * 2), 80)  # log-spaced so every bar has the same width on a log axis
ax.hist(d, bins=bins)
ax.axvline(BUDGET_US, color="red", linestyle="--", label=f"budget 1/fs = {BUDGET_US:.0f} µs")
ax.axvline(np.percentile(d, 99), color="black", linestyle=":", label="99th percentile")
ax.set_xscale("log")
ax.set_yscale("log")  # the few slow samples would be invisible on a linear count axis
ax.set_xlabel("Processing time per sample (µs)")
ax.set_ylabel("Number of samples")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(PLOTS, "timing_histogram.svg"))
plt.show()
