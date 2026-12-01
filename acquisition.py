"""Sample sources: the live Attys board, or a recorded .tsv file.

Both put (time_s, ch1_volts, ch2_volts) tuples on the `samples` queue.
"""
import queue
import threading
import time

import numpy as np

FS = 250


class ReplaySource:

    """
    ReplaySource: Used to parse the .tsv files sampled by the ATTYS board.
    """

    def __init__(self, path):
        data = np.loadtxt(path)
        self._rows = data[:, [0, 7, 8]].tolist()
        self.samples = queue.Queue()
        self._stopping = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    @property
    def running(self):
        return self._thread.is_alive()

    def start(self):
        self._thread.start()

    def stop(self):
        self._stopping.set()
        self._thread.join()

    def _run(self):
        due = time.monotonic()
        for row in self._rows:
            due += 1 / FS
            if self._stopping.wait(max(0.0, due - time.monotonic())):
                return
            self.samples.put(tuple(row))


class AttysSource:
    """
    AttysSource: Live stream data from the ATTYS board.
    """
    running = True

    def __init__(self):
        import pyattyscomm

        print("Searching for the Attys...")
        self._scan = pyattyscomm.AttysScan()
        self._scan.scan(10)
        if self._scan.getNAttysDevices() == 0:
            raise RuntimeError("No Attys found. Is it on, and attys-scope closed?")

        print("Connected to Attys Board.")
        self._attys = self._scan.getNAttysDevicesComm(0)
        self._attys.setAdc_samplingrate_index(pyattyscomm.AttysComm.ADC_RATE_250HZ)

        samples = self.samples = queue.Queue()
        ch1 = pyattyscomm.AttysComm.INDEX_Analogue_channel_1
        ch2 = pyattyscomm.AttysComm.INDEX_Analogue_channel_2

        class Callback(pyattyscomm.SampleCallback):
            def hasSample(self, t, data):
                samples.put((t, data[ch1], data[ch2]))

        self._callback = Callback()
        pyattyscomm.connectCallback(self._attys, self._callback)

    def start(self):
        self._attys.start()

    def stop(self):
        self._attys.quit()
        self._attys.closeSocket()
