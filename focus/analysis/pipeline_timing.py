"""
Pipeline optimisation table: where does the time go per sample and per plot frame?
Run: env/bin/python -m focus.analysis.pipeline_timing [signal/recording.tsv]
"""
import os
import sys
import timeit
from collections import deque
from time import perf_counter
import numpy as np
import pyqtgraph as pg
from focus.iir.iir import IIRChain, IIR2, OptimisedIIR2
from focus.iir.design import FS, LOWPASS, HIGHPASS
from focus.realtime.pipeline import Pipeline

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WINDOW = 5 * FS  # samples on screen, as in r_plot
FRAME_S = 0.030  # r_plot redraws every 30 ms
FRAMES = 200

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "signal", "eog1.tsv")
rows = np.loadtxt(path)[:, [0, 7, 8]].tolist()  # time, ch1, ch2 as plain floats, like ReplaySource
print(f"{os.path.basename(path)}: {len(rows)} samples")

# 1. Per-sample processing with each filter class
for cls in (IIR2, OptimisedIIR2):
    pipeline = Pipeline()
    pipeline.chain = IIRChain(np.vstack([LOWPASS, HIGHPASS]), cls)
    for row in rows:
        pipeline.handle_sample(*row)
    d = np.array(pipeline.durations) * 1e6
    print(f"handle_sample, {cls.__name__}: mean {d.mean():.2f} µs, 99th percentile {np.percentile(d, 99):.2f} µs")

# 2. Redrawing both curves (setData + paint), as r_plot does each frame
app = pg.mkQApp("timing")
window = pg.GraphicsLayoutWidget()
window.resize(1000, 600)  # same size as r_plot
curves = [window.addPlot(row=i, col=0).plot() for i in range(2)]
window.show()
x = np.arange(1 - WINDOW, 1) / FS
y = np.random.default_rng(0).standard_normal(WINDOW)
draw = []
for i in range(FRAMES):
    start = perf_counter()
    for curve in curves:
        curve.setData(x, y + i)  # new data each frame, so it really repaints
    app.processEvents()  # the paint happens here
    draw.append(perf_counter() - start)
draw = np.array(draw[20:]) * 1e3  # skip the first frames (window setup)
window.close()
print(f"redraw per frame: mean {draw.mean():.2f} ms, 99th percentile {np.percentile(draw, 99):.2f} ms")
for name, per_second in (("every sample", FS), ("every 30 ms", 1 / FRAME_S)):
    print(f"  redraw {name}: {per_second:.0f}/s x {draw.mean():.2f} ms = {100 * per_second * draw.mean() / 1000:.0f} % of CPU time")

# 3. Converting the plot buffers to arrays each frame (deque -> np.array)
buffer = deque(y.tolist(), maxlen=WINDOW)
prep = timeit.timeit(lambda: (np.arange(1 - WINDOW, 1) / FS, np.array(buffer), np.array(buffer)), number=2000) / 2000
print(f"plot data prep per frame: {prep * 1e6:.1f} µs = {100 * prep * 1e3 / draw.mean():.1f} % of a redraw")
