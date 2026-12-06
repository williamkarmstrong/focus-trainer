import os
import numpy as np
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # focus_trainer/
PLOTS = os.path.join(ROOT, "plots")
SIGNAL = os.path.join(ROOT, "signal")
RECORDINGS = ["eog1", "attys-test"]
EOG_COLUMN = 7  # attys-scope: ADC channel 1, in volts
FS = 250

SAVE = True

def load_signal(name):
    data = np.loadtxt(os.path.join(SIGNAL, name + ".tsv"))
    gaps = np.flatnonzero(np.diff(data[:, 0]) > 1.5 / FS)
    for i in gaps:
        print(f"{name}: timestamp gap of {data[i + 1, 0] - data[i, 0]:.2f}s at t = {data[i, 0]:.2f}s")
    eog = data[:, EOG_COLUMN] * 1e6  # V -> µV
    return np.arange(len(eog)) / FS, eog

def spectrum(x):
    amp = 2 * np.abs(np.fft.rfft(x - x.mean())) / len(x)
    return np.fft.rfftfreq(len(x), 1 / FS), amp

def plot_time(t, x, name):
    fig, ax = plt.subplots(figsize=(6.3, 2.5))
    ax.plot(t, x - x.mean(), linewidth=0.5)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Amplitude (µV)")
    ax.set_xlim(t[0], t[-1])
    ax.grid(alpha=0.3)
    save_svg(fig, name + "_time")

def plot_spectrum(x, name):
    f, amp = spectrum(x)
    fig, (full_ax, zoom_ax) = plt.subplots(2, 1, figsize=(6.3, 4))
    for ax, fmax in ((full_ax, FS / 2), (zoom_ax, 20)):
        ax.plot(f, amp, linewidth=0.5)
        ax.set_xlim(0, fmax)
        ax.set_xlabel("Frequency (Hz)")
        ax.set_ylabel("Amplitude (µV)")
        ax.grid(alpha=0.3)
    save_svg(fig, name + "_spectrum")

def save_svg(fig, filename):
    fig.tight_layout()
    if SAVE:
        os.makedirs(PLOTS, exist_ok=True)
        fig.savefig(os.path.join(PLOTS, filename + ".svg"))

if __name__ == "__main__":
    for name in RECORDINGS:
        t, x = load_signal(name)
        plot_time(t, x, name)
        plot_spectrum(x, name)
    plt.show()
