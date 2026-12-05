"""
Live plots, focus estimate, sound alert and a guided accuracy test.
Run with python -m focus.realtime.live

    (no arguments)          guided test on the Attys
    FILE.tsv                the same on a replay
    --free                  no instructions, just watch the estimate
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

from focus.realtime import alert, monitor
from focus.realtime.acquisition import FS, AttysSource, ReplaySource
from focus.realtime.detector import ACTIVE_UV, GAP_S, WINDOW_S, Detector
from focus.realtime.pipeline import RATE_LIMIT

SHOW_S = 10
OUT_DIR = os.path.expanduser("~/Documents")
STEPS = [(0, 30, "Look at the screen and sit still (settling)"),
         (30, 90, "READ on the laptop (this sets your baseline)"),
         (90, 120, "Use your PHONE, held below the screen"),
         (120, 135, "CLOSE your eyes until you hear the high tone"),
         (135, 165, "TALK to your teammate"),
         (165, 225, "READ on the laptop again"),
         (225, 1e9, "Finished. Close this window to see your score")]
COLOURS = {"LOCKED IN": "#1b7f3b", "PROCRASTINATING": "#b3261e",
           "SIGNAL LOST": "#8a6100", "NO DATA": "#8a6100"}


def main():
    flags = set(sys.argv[1:])
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    guided, sound = "--free" not in flags, "--mute" not in flags
    source = ReplaySource(files[0]) if files else AttysSource()
    detector = Detector()

    app = pg.mkQApp("Focus Trainer")
    window = QtWidgets.QWidget()
    window.setWindowTitle("Focus Trainer: live test")
    window.resize(1000, 700)
    layout = QtWidgets.QVBoxLayout(window)
    instruction, status = QtWidgets.QLabel("Waiting for data"), QtWidgets.QLabel("")
    instruction.setStyleSheet("font-size: 22px; font-weight: bold; padding: 6px;")
    plots = pg.GraphicsLayoutWidget()
    for widget in (instruction, status, plots):
        layout.addWidget(widget)
    curves = []
    for row, label in enumerate(("Raw EOG, ch1 (mV)", "Filtered EOG (uV)")):
        plot = plots.addPlot(row=row, col=0)
        plot.setLabel("left", label)
        plot.setLabel("bottom", "Time (s)")
        plot.getAxis("left").enableAutoSIPrefix(False)
        plot.setXRange(-SHOW_S, 0)
        plot.showGrid(x=True, y=True, alpha=0.3)
        curves.append(plot.plot())
    plot.setYRange(-600, 600)
    for level in (ACTIVE_UV, -ACTIVE_UV):
        plot.addLine(y=level, pen=pg.mkPen("y", style=QtCore.Qt.PenStyle.DashLine))

    buffers = [deque(maxlen=SHOW_S * FS) for _ in range(2)]
    path = os.path.join(OUT_DIR, time.strftime("live-test-%H%M%S.tsv"))
    header = "# live test: time, columns 7 and 8 are ch1 and ch2 in volts\n"
    out = open(path, "w")
    out.write(header)
    first = None
    step = None
    beeped_at = -1e9
    last_warning = float("-inf")  # first slow sample always warns
    last_arrival = time.monotonic()
    now_t = 0.0
    last_t = None

    def update():
        nonlocal first, step, beeped_at, last_warning, last_arrival, now_t, last_t, detector
        received = False
        while True:
            try:
                t, ch1, ch2 = source.samples.get_nowait()
            except queue.Empty:
                break
            received = True
            gap = last_t is not None and not 0 < t - last_t < GAP_S
            last_t = t
            if gap and guided and detector.baseline is None:
                # the baseline would no longer match the instructions, so begin again
                print("Data dropped before calibration finished: restarting the test", flush=True)
                detector, first, step, beeped_at = Detector(), None, None, -1e9
                out.seek(0)
                out.truncate()
                out.write(header)
                for buffer in buffers:
                    buffer.clear()
            elif gap:
                print(f"Data gap at {monitor.clock(now_t)}: that part of the score is unreliable",
                      flush=True)
            first = t if first is None else first
            now_t = t - first
            out.write(f"{t:.6f}\t0\t0\t0\t0\t0\t0\t{ch1:.9e}\t{ch2:.9e}\n")
            start = time.perf_counter()
            ring = detector.update(t, ch1)
            took = time.perf_counter() - start
            if took > 1 / FS and start - last_warning > RATE_LIMIT:
                print(f"Warning: sample took {took * 1000:.2f} ms, budget {1000 / FS:.1f} ms", flush=True)
                last_warning = start
            if ring:
                beeped_at = now_t
                print(f"{monitor.clock(now_t)}  ALERT: {detector.reason}", flush=True)
                if sound:
                    alert.alert()
            elif detector.state != "PROCRASTINATING":
                alert.silence()
            buffers[0].append(ch1 * 1000)
            buffers[1].append(detector.y)

        if received:
            last_arrival = time.monotonic()
            x = np.arange(1 - len(buffers[0]), 1) / FS
            for curve, buffer in zip(curves, buffers):
                curve.setData(x, np.array(buffer))
        if first is None:
            waited = time.monotonic() - last_arrival
            if waited > 8:
                instruction.setText(f"NO DATA after {waited:.0f} s: close this window, "
                                    "switch the Attys off and on, then run again")
            return

        if guided:
            index = next(i for i, (a, b, _) in enumerate(STEPS) if a <= now_t < b)
            a, b, text = STEPS[index]
            left = f"  ({b - now_t:.0f} s left)" if b < 1e9 else ""
            instruction.setText(f"{monitor.clock(now_t)}   {text}{left}")
            if index != step:
                if step is not None and sound:
                    alert.cue()
                step = index
        else:
            instruction.setText(f"{monitor.clock(now_t)}   Watching")

        state = "NO DATA" if time.monotonic() - last_arrival > 1.5 else detector.state
        detail = detector.reason if state == detector.state else "waiting for the board"
        if detector.baseline is not None:
            detail += (f"    eyes busy {100 * detector.activity():.0f}% (flags above "
                       f"{100 * detector.limit():.0f}%)    blinks in {WINDOW_S} s: {len(detector.blinks)}")
        if state == "NO DATA":
            alert.silence()
        mark = "    ALERT" if now_t - beeped_at < 3 else ""
        status.setText(f"{state}    {detail}{mark}")
        status.setStyleSheet(f"font-size: 18px; padding: 10px; color: white;"
                             f"background: {COLOURS.get(state, '#555555')};")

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
        if guided and first is not None and now_t > 90:
            print("--- score for this run ---")
            monitor.offline(path, True)
        # the library can hang while closing a dead connection, so do not wait for ever
        closing = threading.Thread(target=source.stop, daemon=True)
        closing.start()
        closing.join(5)
        if closing.is_alive():
            print("The board connection did not close cleanly; exiting anyway.", flush=True)
            os._exit(0)


if __name__ == "__main__":
    main()
