import queue
import sys
import time
import numpy as np
from focus.realtime.acquisition import AttysSource, ReplaySource
from focus.realtime.pipeline import Pipeline

def main():
    files = [arg for arg in sys.argv[1:] if arg != "--slow"]
    pipeline = Pipeline(slow="--slow" in sys.argv)
    source = ReplaySource(files[0]) if files else AttysSource()
    source.start()

    count = 0
    rates = []  # samples processed per one-second window
    latest = None
    last_report = time.monotonic()
    try:
        while source.running or not source.samples.empty():
            try:
                latest = source.samples.get(timeout=0.1)
                pipeline.handle_sample(*latest)
                count += 1
            except queue.Empty:
                pass

            now = time.monotonic()
            if now - last_report >= 1.0:
                rate = count / (now - last_report)
                rates.append(rate)  # a dropout second counts as 0 Hz, so it shows in the mean
                if count == 0:
                    print("No samples in the last second")
                else:
                    t, ch1, ch2 = latest
                    print(f"t={t:7.2f} s  ch1={ch1 * 1000:8.3f} mV  "
                          f"ch2={ch2 * 1000:8.3f} mV  "
                          f"rate={rate:5.1f} Hz  "
                          f"backlog={source.samples.qsize()}")
                count = 0
                last_report = now
    except KeyboardInterrupt:
        pass
    finally:
        source.stop()
        if rates:
            print(f"Measured fs: {np.mean(rates):.1f} ± {np.std(rates):.1f} Hz "
                  f"(n = {len(rates)} one-second windows)")


if __name__ == "__main__":
    main()
