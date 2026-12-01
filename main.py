import os
import numpy as np
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLOTS = os.path.join(ROOT, "plots")
SIGNAL = os.path.join(ROOT, "signal")
TEST1 = os.path.join(SIGNAL, "emg_5.tsv")
TEST2 = os.path.join(SIGNAL, "ecg_5.tsv")
ECG_COLUMN = 7
FS = 250

SAVE = True

def load_signal(file):
    data = np.loadtxt(file)
    time = data[:, 0]
    ecg = data[:, ECG_COLUMN]
    return time, ecg

def time_to_freq(ecg):
    n = len(ecg)
    spectrum = np.fft.fft(ecg)
    bins = np.arange(1, n // 2 + 1)
    freqs = bins * FS / n
    amp = 2 * np.abs(spectrum[bins]) / n
    return freqs, 20 * np.log10(amp)

def plot(time, sig, filename):
    fig, (time_ax, spec_ax) = plt.subplots(2, 1, figsize=(6.3, 4))

    time_ax.plot(time, (sig - sig.mean()) * 1000, linewidth=0.5)
    time_ax.set_xlabel("Time (s)")
    time_ax.set_ylabel("Amplitude (mV)")
    time_ax.set_xlim(time[0], time[-1])
    time_ax.grid(alpha=0.3)

    spec_ax.plot(*time_to_freq(sig), linewidth=0.5)
    spec_ax.set_xlabel("Frequency (Hz)")
    spec_ax.set_ylabel("Amplitude (dBV)")
    spec_ax.set_xlim(0, FS / 2)
    spec_ax.grid(alpha=0.3)

    fig.tight_layout()
    save_svg(fig, filename)

def save_svg(fig, filename):
    if SAVE:
        os.makedirs(PLOTS, exist_ok=True)
        fig.savefig(os.path.join(PLOTS, filename + ".svg"))

if __name__ == "__main__":
    t1, x1 = load_signal(TEST1)
    t2, x2 = load_signal(TEST2)
    plot(t1, x1, "plot_1")
    plot(t2, x2, "plot_2")
    plt.show()