import numpy as np
from scipy.signal import butter, sosfreqz
from focus.analysis.raw_plots import load_signal, spectrum, FS
from focus.iir.design import LOWPASS


def band(f, low, high):
    """True for the bins with low < f <= high."""
    return (f > low) & (f <= high)


def power_threshold(f, power, threshold=0.95):
    """Frequency below which `threshold` of the power sits."""
    running = np.cumsum(power)
    normalised = running / running[-1]
    first = np.argmax(normalised >= threshold)
    return f[first]


def reduction(sos, freq):
    """Gain of the filter at freq, as a ratio and in dB."""
    _, h = sosfreqz(sos, worN=[freq], fs=FS)
    ratio = np.abs(h[0])
    return ratio, 20 * np.log10(ratio)


if __name__ == "__main__":
    t, eog = load_signal("attys-test")

    # Delta f and bins from 0 to 0.1Hz
    f, amp = spectrum(eog)
    power = amp**2  # power per bin
    total_power = np.sum(power)
    delta_f = f[1]
    drift = band(f, 0, 0.1)
    print(f"Delta f = {delta_f:.5f}Hz")
    print(f"No. of bins between 0 and 0.1Hz: {np.sum(drift)}")

    # Fractional power of the drift (0 to 0.1Hz)
    fractional_power = np.sum(power[drift]) / total_power
    print(f"The fraction of power between 0 and 0.1Hz: {fractional_power:.3f}")

    # Fractional power of mains (45 to 55Hz)
    mains = band(f, 45, 55)
    fractional_power = np.sum(power[mains]) / total_power
    print(f"The fraction of power between 45Hz and 55Hz: {fractional_power:.3f}")

    # Find when 95% of cumulative power is reached
    freq = power_threshold(f[1:], power[1:])
    print(f"95% of cumulative power reached at: {freq:.2f}Hz")

    # Find when 95% of blink cumulative power is reached
    blinks = band(f, 0.1, 45)
    freq = power_threshold(f[blinks], power[blinks])
    print(f"95% of cumulative power for blinks (0.1 to 45Hz) reached at: {freq:.2f}Hz")

    # Raw 50Hz amplitude: the largest bin near 50Hz, as mains is not exactly 50.000Hz
    near_50hz = band(f, 49.5, 50.5)
    peak = np.argmax(amp[near_50hz])
    amp_50hz = amp[near_50hz][peak]
    print(f"Amplitude of mains: {amp_50hz:.1f}uV at {f[near_50hz][peak]:.2f}Hz")

    # 3.1Hz and 50Hz reduction for a 10Hz and a 20Hz lowpass
    LOWPASS_20 = butter(4, 20, fs=FS, output="sos")
    for cutoff, sos in ((10, LOWPASS), (20, LOWPASS_20)):
        _, db = reduction(sos, 3.1)
        print(f"With my 4th order butterworth at {cutoff}Hz, 3.1Hz is reduced by: {db:.2g}dB")

        ratio, db = reduction(sos, 50)
        print(f"With my 4th order butterworth at {cutoff}Hz, 50Hz is reduced by {db:.1f}dB, at a ratio of {ratio:.6f}")
        print(f"Whats left of 50Hz: {amp_50hz * ratio:.2f}uV")
