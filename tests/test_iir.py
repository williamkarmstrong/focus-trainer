import pytest
import numpy as np
from scipy.signal import sosfilt, sosfreqz
from focus.iir.iir import IIR1, IIR2, OptimisedIIR2, NP_IIR2, IIRChain
from focus.iir.design import LOWPASS, HIGHPASS

FS = 250
CLASSES = (IIR1, IIR2, OptimisedIIR2)

def run(f, x):
    """Feeds samples one at a time like the realtime callback."""
    return [f(x_n) for x_n in x]


def decays(sos, N):
    """Helper function to return true or false if the impulse decays (false for NaN)."""
    sample = np.concatenate((np.array([1]), np.zeros(N-1)))
    out = run(IIRChain(sos).filter, sample)
    early = np.abs(out[1:N//2]).max() # peak in first half
    late = np.abs(out[N//2:]).max()   # peak in second half
    return late < 0.01 * early        # if second peak is lower then impulse is decaying


def impulse_response(sos, cls, N):
    x = np.zeros(N)
    x[0] = 1
    return run(IIRChain(sos, cls).filter, x)


@pytest.mark.parametrize("cls", CLASSES)
def test_impulse_matches_hand_worked(cls):
    """Test the impulse response matches hand calculated impulse response."""
    biquad = cls(0.2, 0.3, 0.1, -1.2, 0.5)
    np.testing.assert_allclose(
        run(biquad.filter, [1, 0, 0, 0, 0]),  # actual filter y(n)
        [0.2, 0.54, 0.648, 0.5076, 0.28512],  # expected hand calculated y(n)
        rtol=1e-12                            # y(n) tolerance
        )


@pytest.mark.parametrize("sos", [LOWPASS, HIGHPASS])
def test_impulse_stable(sos):
    """Check every biquad's poles are inside the unit circle."""
    for row in sos:
        assert np.abs(np.roots(row[3:])).max() < 1 # the max radius of every biquad's pole should be < 1


@pytest.mark.parametrize("sos", [LOWPASS, HIGHPASS])
def test_chain_impulse_decays(sos):
    """Test the impulse response is stable for a chain and therefore decays over time."""
    assert decays(sos, 30_000)


@pytest.mark.parametrize("sos, dc_gain", [(LOWPASS, 1), (HIGHPASS, 0)])
def test_response_settles_DC(sos, dc_gain):
    """Test a lowpass passes DC and a highpass blocks it."""
    N = 30_000
    step = np.ones(N)
    for cls in CLASSES:
        out = run(IIRChain(sos, cls).filter, step)
        worst_error = np.abs(np.array(out[3*N//4:]) - dc_gain).max()
        assert worst_error < 1e-9 # some tolerance level tested from last quarter samples


@pytest.mark.parametrize("sos", [LOWPASS, HIGHPASS])
def test_chain_matches_sosfilt(sos):
    """Test the cascading sections against sosfilt"""
    X = np.random.default_rng(0).standard_normal(5000)
    sosfilt_iir = sosfilt(sos, X)
    for cls in CLASSES:
        np.testing.assert_allclose(
            run(IIRChain(sos, cls).filter, X),
            sosfilt_iir,
            atol=1e-10
        )


@pytest.mark.parametrize("freq", [2, 10, 30]) # passband, cutoff, stopband
def test_sine_gain_matches_sosfreqz(freq):
    """Steady state sine gain of the chain matches the designed response"""
    n = np.arange(5 * FS) # 5s
    x = np.sin(2 * np.pi * freq * n / FS)
    for cls in CLASSES:
        out = np.array(run(IIRChain(LOWPASS, cls).filter, x))
        tail = out[4*len(n)//5:] # last 1s, transient is gone
        measured = np.sqrt(2 * np.mean(tail ** 2))
        _, h = sosfreqz(LOWPASS, worN=[freq], fs=FS)
        expected = np.abs(h[0])
        np.testing.assert_allclose(
            20 * np.log10(measured),
            20 * np.log10(expected), 
            atol=0.1
        )


@pytest.mark.parametrize("sos", [LOWPASS, HIGHPASS])
def test_chain_is_product_of_sections_time(sos):
    """Chain response equals the convolution of each biquad's time domain response."""
    N = 2 ** 15
    for cls in CLASSES:
        h_0 = impulse_response(sos[0:1], cls, N)
        h_1 = impulse_response(sos[1:2], cls, N)
        h = impulse_response(sos, cls, N)
        np.testing.assert_allclose(h, np.convolve(h_0, h_1)[:N], atol=1e-10)


@pytest.mark.parametrize("sos", [LOWPASS, HIGHPASS])
def test_chain_is_product_of_sections_freq(sos):
    """Chain response equals the product of each biquad's frequency response."""
    N = 2 ** 15
    for cls in CLASSES:
        h_0 = impulse_response(sos[0:1],cls, N)
        h_1 = impulse_response(sos[1:2], cls, N)
        h = impulse_response(sos, cls, N)
        np.testing.assert_allclose(
            np.fft.rfft(h), 
            np.fft.rfft(h_0) * np.fft.rfft(h_1),
            atol=1e-10)
