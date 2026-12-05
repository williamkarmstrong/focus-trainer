import numpy as np
from focus.iir.design import FS
from focus.realtime.detector import DriverMonitor

STRAIGHT = np.array([-6.7, 0.0, 0.0])


def eog(seconds):
    return (-90000 + np.random.default_rng(0).normal(0, 5, seconds * FS))      # uV


def step(signal, start, stop, size, ramp=0.1):
    """Adds a movement that ramps up, holds, and ramps back."""
    t = np.arange(len(signal)) / FS
    signal += size * (np.clip((t - start) / ramp, 0, 1) - np.clip((t - stop) / ramp, 0, 1))


def run(uv, accel=None):
    monitor = DriverMonitor()
    accel = np.tile(STRAIGHT, (len(uv), 1)) if accel is None else accel
    return [monitor.update(i / FS, v * 1e-6, a) for i, (v, a) in enumerate(zip(uv, accel))]


def test_blinks_do_not_alarm():
    uv = eog(60)
    for start in range(30, 55, 3):
        step(uv, start, start + 0.2, 500)
    assert set(run(uv)[28 * FS:]) == {"ALERT"}


def test_eyes_held_closed_alarm_until_reopened():
    uv = eog(60)
    step(uv, 35, 40, 600)
    states = run(uv)
    assert states[36 * FS] == "ALERT"
    assert states[38 * FS] == "EYES CLOSED"
    assert states[42 * FS] == "ALERT"


def test_looking_down_alarms_until_back():
    uv = eog(60)
    step(uv, 35, 41, -600)
    states = run(uv)
    assert states[39 * FS] == "LOOKING DOWN"
    assert states[43 * FS] == "ALERT"


def test_head_nod_alarms_until_straight():
    accel = np.tile(STRAIGHT, (60 * FS, 1))
    angle = np.radians(35)
    accel[35 * FS:42 * FS] = 6.7 * np.array([-np.cos(angle), np.sin(angle), 0])
    states = run(eog(60), accel)
    assert states[34 * FS] == "ALERT"
    assert states[39 * FS] == "HEAD NOT STRAIGHT"
    assert states[45 * FS] == "ALERT"


def test_calibration_recovers_after_a_dropout():
    monitor = DriverMonitor()
    times = np.r_[np.arange(8 * FS) / FS, 40 + np.arange(15 * FS) / FS]    # drops mid-calibration
    states = [monitor.update(t, v * 1e-6, STRAIGHT) for t, v in zip(times, eog(23))]
    assert states[8 * FS - 1] == "CALIBRATING"
    assert states[-1] == "ALERT"
    assert monitor.calibrated
