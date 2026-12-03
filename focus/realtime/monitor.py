"""
Focus monitor in the terminal. Run with python -m focus.realtime.monitor

    (no arguments)        live from the Attys, with sound
    FILE.tsv              replay in real time, with sound
    FILE.tsv --fast       whole file at once, no sound, prints a summary
    FILE.tsv --score      as --fast, compared with the labelled schedule
"""
import queue
import sys
import time

import numpy as np

from focus.realtime.acquisition import AttysSource, ReplaySource
from focus.realtime.alert import alert, silence
from focus.realtime.detector import Detector

# seconds from the start of the labelled recording: (from, to, what you did, should be flagged)
SCHEDULE = [(90, 120, "phone", True), (120, 135, "eyes closed", True),
            (135, 165, "talking", True), (165, 225, "reading", False)]


def clock(t):
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def report(detector, t, ring, shown):
    if detector.state != shown[0]:
        why = f"  ({detector.reason})" if detector.reason else ""
        print(f"{clock(t)}  {detector.state}{why}", flush=True)
        shown[0] = detector.state
    if ring:
        print(f"{clock(t)}  >>> ALERT: {detector.reason}", flush=True)


def offline(path, score):
    data = np.loadtxt(path, usecols=(0, 7))
    d, shown, states, beeps = Detector(), [None], [], []
    for t, v in data:
        ring = d.update(t, v)
        report(d, t - data[0, 0], ring, shown)
        states.append(d.state)
        if ring:
            beeps.append(t - data[0, 0])
    states, t = np.array(states), data[:, 0] - data[0, 0]
    print()
    for name in ("SETTLING", "CALIBRATING", "LOCKED IN", "PROCRASTINATING", "SIGNAL LOST"):
        print(f"{name:16s}{np.sum(states == name) / 250:6.1f} s")
    print(f"alerts: {len(beeps)}   baseline busy fraction: {d.baseline}")
    if score:
        print("\nlabelled segment      time        flagged   wanted")
        for a, b, what, want in SCHEDULE:
            s = (t >= a) & (t < b)
            if not s.any():
                print(f"{what:20s}  not in this file")
                continue
            flagged = np.mean(states[s] == "PROCRASTINATING")
            print(f"{what:20s}  {clock(a)}-{clock(b)}   {100 * flagged:5.0f} %   {'high' if want else 'low'}")


def realtime(source):
    d, shown = Detector(), [None]
    source.start()
    last = time.monotonic()
    try:
        while source.running or not source.samples.empty():
            try:
                t, ch1, _ = source.samples.get(timeout=0.2)
            except queue.Empty:
                if time.monotonic() - last > 2 and shown[0] != "NO DATA":
                    print("NO DATA from the board", flush=True)
                    shown[0] = "NO DATA"
                    silence()
                continue
            last = time.monotonic()
            report(d, t, ring := d.update(t, ch1), shown)
            if ring:
                alert()
            elif d.state != "PROCRASTINATING":
                silence()
    except KeyboardInterrupt:
        pass
    finally:
        source.stop()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args and ({"--fast", "--score"} & set(sys.argv)):
        offline(args[0], "--score" in sys.argv)
    else:
        realtime(ReplaySource(args[0]) if args else AttysSource())
