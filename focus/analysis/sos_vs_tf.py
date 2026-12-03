import os
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import butter, lfilter
from focus.iir.iir import IIRChain

FS = 250
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLOTS = os.path.join(ROOT, "plots")   # focus_trainer/plots


def run(f, x):
    """Feeds samples one at a time like the realtime callback."""
    return [f(x_n) for x_n in x]


def to_float32(coeffs):
    """Round coefficients to float32 precision (~7 digits), then back to float64."""
    return np.asarray(coeffs).astype(np.float32).astype(np.float64)


def tf_max_radius(a):
    """Largest pole radius of a single transfer function's denominator."""
    return np.abs(np.roots(a)).max()


def sos_max_radius(sos):
    """Largest pole radius over all biquads."""
    return max(np.abs(np.roots(row[3:])).max() for row in sos)


def main():
    # Step 1: the same filter, stored two ways
    sos64 = butter(4, 0.1, "highpass", fs=FS, output="sos")
    b64, a64 = butter(4, 0.1, "highpass", fs=FS)

    # Step 2: round both
    sos32, b32, a32 = to_float32(sos64), to_float32(b64), to_float32(a64)

    # Step 3: theory, where are the poles?
    print("a (tf) =", a64)
    print(f"float64: tf max r = {tf_max_radius(a64):.9f}, SOS max r = {sos_max_radius(sos64):.9f}")
    print(f"float32: tf max r = {tf_max_radius(a32):.9f}, SOS max r = {sos_max_radius(sos32):.9f}")

    # Step 4: behaviour, impulse through each
    N = 20 * FS
    x = np.zeros(N)
    x[0] = 1
    t = np.arange(N) / FS
    h_sos32 = np.array(run(IIRChain(sos32).filter, x))
    h_tf64 = lfilter(b64, a64, x)     # tf, unrounded (reference)
    h_tf32 = lfilter(b32, a32, x)     # tf, rounded

    # Step 5: figure
    fig, ax = plt.subplots(figsize=(6.3, 3))
    ax.semilogy(t[1:], np.abs(h_tf32[1:]), label="tf, float32 coefficients", linewidth=0.8)
    ax.semilogy(t[1:], np.abs(h_tf64[1:]), label="tf, float64 coefficients", linewidth=0.8)
    ax.semilogy(t[1:], np.abs(h_sos32[1:]), "--", label="SOS, float32 coefficients", linewidth=0.8)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("|h(n)|")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS, "sos_vs_tf.svg"))
    plt.show()


if __name__ == "__main__":
    main()