"""
Driver monitor with live plots and an alarm. Run with python -m focus.realtime.drive

    (no arguments)          live from the Attys, mounted on the head
    FILE.tsv                replay a recording
    --test                  guided eye-closure and head-nod test, scored at the end
    --report FILE.tsv       list the alarms in a recording, without a window
    --mute                  no sound
"""
import os
import queue
import signal
import sys
import threading
import time
from collections import deque

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtWidgets

from focus.realtime import alert
from focus.realtime.acquisition import FS, AttysSource, ReplaySource
from focus.realtime.driver import ALARMS, TILT_ON_DEG, DriverMonitor
from focus.realtime.monitor import clock

SHOW_S = 10
OUT_DIR = os.path.expanduser("~/Documents")
COLOURS = {"ALERT": "#1b7f3b", "SETTLING": "#555555", "CALIBRATING": "#1d5fa8",
           "NO DATA": "#8a6100", **{name: "#b3261e" for name in ALARMS}}
ADVICE = {"SETTLING": "Sit still", "CALIBRATING": "Head straight, look ahead, blink normally",
          "ALERT": "Driver alert", "NO DATA": "Waiting for the board",
          "EYES CLOSED": "Open your eyes and blink", "LOOKING DOWN": "Eyes on the road",
          "HEAD NOT STRAIGHT": "Lift your head"}
FIRST_TRIAL_S = 20


def trials():
    """(start, length, what) for the guided test."""
    plan, t = [], FIRST_TRIAL_S
    for _ in range(3):
        for length in (0.5, 1, 2, 3):
            plan.append((t, length, "close"))
            t += length + 8
    for _ in range(3):
        plan.append((t, 3, "nod"))
        t += 11
    return plan, t


def instruction(now):
    plan, end = trials()
    if now >= end:
        return "Finished: close this window", None
    for index, (start, length, what) in enumerate(plan):
        if start <= now < start + length:
            return ("CLOSE YOUR EYES" if what == "close" else "NOD: HEAD DOWN"), (index, True)
        if now < start:
            wait = "Eyes open, head straight" if index else "Get ready"
            return f"{wait}   (next in {start - now:.0f} s)", (index - 1, False)
    return "Eyes open, head straight", (len(plan) - 1, False)


def report(path, score=False):
    data = np.loadtxt(path, usecols=(0, 1, 2, 3, 7))
    monitor, state, spells = DriverMonitor(), None, []
    t = data[:, 0] - data[0, 0]
    for row, now in zip(data, t):
        new = monitor.update(row[0], row[4], row[1:4])
        if new != state:
            if state in ALARMS:
                spells[-1][1] = now
            if new in ALARMS:
                spells.append([now, t[-1], new])
            state = new
    for start, end, name in spells:
        print(f"{clock(start)}  {name:18s} for {end - start:4.1f} s")
    print(f"{len(spells)} alarms, {monitor.blink_count} blinks")
    if score:
        plan, _ = trials()
        print("\ntrial     held     alarm within the trial or 1 s after")
        for start, length, what in plan:
            if start + length > t[-1]:
                break
            hit = any(a < start + length + 1 and b > start for a, b, _ in spells)
            print(f"{what:8s} {length:4.1f} s   {'yes' if hit else 'no'}")


def main():
    flags = set(sys.argv[1:])
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--report" in flags:
        return report(files[0], "--test" in flags)
    testing, sound = "--test" in flags, "--mute" not in flags
    source = ReplaySource(files[0], motion=True) if files else AttysSource(motion=True)
    monitor = DriverMonitor()

    app = pg.mkQApp("Driver Monitor")
    window = QtWidgets.QWidget()
    window.setWindowTitle("Driver Monitor")
    window.resize(1000, 750)
    layout = QtWidgets.QVBoxLayout(window)
    status, prompt = QtWidgets.QLabel("Waiting for data"), QtWidgets.QLabel("")
    prompt.setStyleSheet("font-size: 20px; font-weight: bold; padding: 4px;")
    prompt.setVisible(testing)
    plots = pg.GraphicsLayoutWidget()
    for widget in (status, prompt, plots):
        layout.addWidget(widget)
    curves = []
    for row, label in enumerate(("Raw EOG (mV)", "Filtered EOG (uV)", "Head tilt (degrees)")):
        plot = plots.addPlot(row=row, col=0)
        plot.setLabel("left", label)
        plot.getAxis("left").enableAutoSIPrefix(False)
        plot.setXRange(-SHOW_S, 0)
        plot.showGrid(x=True, y=True, alpha=0.3)
        curves.append(plot.plot())
    plot.setLabel("bottom", "Time (s)")
    plot.setYRange(0, 60)
    plot.addLine(y=TILT_ON_DEG, pen=pg.mkPen("y", style=QtCore.Qt.PenStyle.DashLine))

    buffers = [deque(maxlen=SHOW_S * FS) for _ in range(3)]
    path = os.path.join(OUT_DIR, time.strftime("drive-%H%M%S.tsv"))
    out = open(path, "w")
    out.write("# drive: time, accelerometer x y z, 0 0 0, ch1, ch2\n")
    first, now_t, sounded_at, cue_key, rate_count = None, 0.0, -1e9, None, 0
    last_arrival = rate_from = time.monotonic()
    rate = 0.0

    def update():
        nonlocal first, now_t, sounded_at, cue_key, rate_count, last_arrival, rate_from, rate
        received = False
        while True:
            try:
                t, ch1, ch2, ax, ay, az = source.samples.get_nowait()
            except queue.Empty:
                break
            received = True
            first = t if first is None else first
            now_t = t - first
            out.write(f"{t:.6f}\t{ax:.6e}\t{ay:.6e}\t{az:.6e}\t0\t0\t0\t{ch1:.9e}\t{ch2:.9e}\n")
            monitor.update(t, ch1, (ax, ay, az))
            buffers[0].append(ch1 * 1000)
            buffers[1].append(monitor.y)
            buffers[2].append(monitor.tilt or 0)
            rate_count += 1
        clock_now = time.monotonic()
        if received:
            last_arrival = clock_now
            x = np.arange(1 - len(buffers[0]), 1) / FS
            for curve, buffer in zip(curves, buffers):
                curve.setData(x, np.array(buffer))
        if clock_now - rate_from >= 1:
            rate, rate_count, rate_from = rate_count / (clock_now - rate_from), 0, clock_now

        state = "NO DATA" if clock_now - last_arrival > 1.5 else monitor.state
        if state in ALARMS:
            if sound and clock_now - sounded_at > 11:      # alert.mp3 lasts about 11 s
                alert.alert()
                sounded_at = clock_now
        else:
            alert.silence()
            sounded_at = -1e9
        tilt = "no motion data" if monitor.tilt is None else f"head tilt {monitor.tilt:.0f} deg"
        status.setText(f"{state}\n{ADVICE[state]}      {tilt}      {rate:.0f} Hz")
        status.setStyleSheet("font-size: 28px; font-weight: bold; padding: 14px; color: white;"
                             f"background: {COLOURS[state]};")
        if testing:
            text, key = instruction(now_t)
            prompt.setText(f"{clock(now_t)}   {text}")
            if key != cue_key and cue_key is not None and sound:
                alert.cue()
            cue_key = key

    timer = QtCore.QTimer()
    timer.timeout.connect(update)
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    window.closeEvent = lambda event: app.quit()
    source.start()
    timer.start(30)
    window.show()
    try:
        app.exec()
    finally:
        timer.stop()
        alert.stop()
        out.close()
        print(f"\nsaved {path}")
        if testing and now_t > FIRST_TRIAL_S:
            report(path, True)
        closing = threading.Thread(target=source.stop, daemon=True)
        closing.start()
        closing.join(5)
        if closing.is_alive():
            print("The board connection did not close cleanly; exiting anyway.", flush=True)
            os._exit(0)


if __name__ == "__main__":
    main()
