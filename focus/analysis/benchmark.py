import timeit, statistics, platform
import numpy as np
from focus.iir.design import LOWPASS, HIGHPASS
from focus.iir.iir import IIR1, IIR2, OptimisedIIR2, IIRChain

N, REPEATS = 100_000, 20
SOS = np.vstack([HIGHPASS, LOWPASS])  # the full filter, as a NumPy array exactly like pipeline.py gets it
x = np.random.default_rng(0).standard_normal(N).tolist()  # plain floats, like the callback gets


def run(chain):
    for s in x:
        chain.filter(s)


CLASSES = [("DF-I", IIR1), ("DF-II", IIR2), ("DF-II optimised", OptimisedIIR2)]

for name, cls in CLASSES:
    times = []
    for _ in range(REPEATS):
        chain = IIRChain(SOS, cls)  # fresh state each run
        times.append(timeit.timeit(lambda: run(chain), number=1) / N * 1e9)
    print(f"{name}: {statistics.mean(times):.0f} ± {statistics.stdev(times):.0f} ns/sample")

print(platform.python_version(), platform.processor())
