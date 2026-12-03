import queue
import signal
import sys
import time
import os
from collections import deque
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore
from focus.realtime.acquisition import FS, AttysSource, ReplaySource
from focus.realtime.pipeline import Pipeline

WINDOW_SECONDS = 5
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    files = [arg for arg in sys.argv[1:] if arg != "--slow"]
    pipeline = Pipeline(slow="--slow" in sys.argv)
    source = ReplaySource(files[0]) if files else AttysSource()

    app = pg.mkQApp("Focus Trainer")
    window = pg.GraphicsLayoutWidget(title="Focus Trainer")
    window.resize(1000, 600)

    buffers = [deque(maxlen=WINDOW_SECONDS * FS) for _ in range(2)]
    curves = []
    for row, label in enumerate(("Raw EOG, ch1 (mV)", "Filtered EOG (µV)")):
        plot = window.addPlot(row=row, col=0)
        plot.setLabel("left", label)
        plot.setLabel("bottom", "Time (s)")
        plot.getAxis("left").enableAutoSIPrefix(False)
        plot.setXRange(-WINDOW_SECONDS, 0)
        plot.showGrid(x=True, y=True, alpha=0.3)
        curves.append(plot.plot())

    last_t = 0.0
    last_arrival = time.monotonic()

    def update():
        nonlocal last_t, last_arrival
        received = False
        while True:
            try:
                last_t, ch1, ch2 = source.samples.get_nowait()
            except queue.Empty:
                break
            buffers[0].append(ch1 * 1000)
            buffers[1].append(pipeline.handle_sample(last_t, ch1, ch2))
            received = True
        if received:
            last_arrival = time.monotonic()
            x = np.arange(1 - len(buffers[0]), 1) / FS
            for curve, buffer in zip(curves, buffers):
                curve.setData(x, np.array(buffer))

        silent = time.monotonic() - last_arrival
        status = f"no data for {silent:.0f} s" if silent > 1 else "receiving"
        window.setWindowTitle(f"Focus Trainer: t={last_t:.0f} s, {status}")

    timer = QtCore.QTimer()
    timer.timeout.connect(update)
    signal.signal(signal.SIGINT, lambda *_: app.quit())

    source.start()
    timer.start(30)
    window.show()
    try:
        app.exec()
    finally:
        source.stop()
        name = "durations_slow.npy" if pipeline.slow else "durations.npy"  # a stress test never overwrites the real timing
        np.save(os.path.join(ROOT, "plots", name), pipeline.durations)

if __name__ == "__main__":
    main()
