import numpy as np
from focus.iir.design import FS
from focus.realtime.detector import Detector


def quiet(seconds):
    """Noise around a large electrode offset, in volts."""
    return (-90000 + np.random.default_rng(0).normal(0, 5, seconds * FS)) * 1e-6


def run(volts, t=None):
    detector = Detector()
    t = np.arange(len(volts)) / FS if t is None else t
    states, alerts = [], []
    for time, value in zip(t, volts):
        if detector.update(time, value):
            alerts.append(time)
        states.append(detector.state)
    return states, alerts


def test_quiet_signal_stays_locked_in():
    states, alerts = run(quiet(150))
    assert states[-1] == "LOCKED IN"
    assert alerts == []


def test_busy_eyes_raise_a_repeating_alert_that_ends():
    volts = quiet(150)
    busy = np.arange(100 * FS, 130 * FS)
    volts[busy] += 500e-6 * np.sin(2 * np.pi * 1.0 * busy / FS)
    states, alerts = run(volts)
    assert states[125 * FS] == "PROCRASTINATING"
    assert 103 <= alerts[0] <= 106
    assert len(alerts) == 3 and alerts[-1] < 130
    assert states[-1] == "LOCKED IN"


def test_blinks_are_not_procrastination():
    volts = quiet(150)
    for start in range(100 * FS, 140 * FS, 3 * FS):
        volts[start:start + FS // 5] += 500e-6
    states, alerts = run(volts)
    assert set(states[95 * FS:]) == {"LOCKED IN"}
    assert alerts == []


def test_gap_in_data_restarts_settling():
    volts = quiet(180)
    t = np.arange(len(volts)) / FS
    t[120 * FS:] += 25
    states, alerts = run(volts, t)
    assert states[121 * FS] == "SETTLING"
    assert states[-1] == "LOCKED IN"
    assert alerts == []
