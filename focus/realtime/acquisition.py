"""
Sample sources: the live Attys board, or a recorded .tsv file.
Both put (time_s, ch1_volts, ch2_volts) tuples on the `samples` queue.
With motion=True the accelerometer is added: (time_s, ch1, ch2, ax, ay, az).
"""
import os
import queue
import threading
import time
import numpy as np

FS = 250
# the board to use, as printed by Bluetooth. Override with:  ATTYS=GN-ATTYS2-XXXX
ATTYS_NAME = "GN-ATTYS2-09F6"

class ReplaySource:
    """
    ReplaySource: Used to parse the .tsv files sampled by the ATTYS board.
    """
    def __init__(self, path, motion=False):
        data = np.loadtxt(path)
        columns = [0, 7, 8, 1, 2, 3] if motion else [0, 7, 8]
        self._rows = data[:, columns].tolist()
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

    def __init__(self, motion=False):
        import pyattyscomm

        print("Searching for the Attys...")
        self._scan = pyattyscomm.AttysScan()
        self._scan.scan(10)
        if self._scan.getNAttysDevices() == 0:
            raise RuntimeError("No Attys found. Is it on, and attys-scope closed?")

        # other people's boards may be in range, so pick ours by name
        found = [self._scan.getAttysName(i) for i in range(self._scan.getNAttysDevices())]
        wanted = os.environ.get("ATTYS", ATTYS_NAME)
        for i, name in enumerate(found):
            if name != wanted:
                self._scan.getAttysComm(i).closeSocket()
        if wanted not in found:
            raise RuntimeError(f"{wanted} not found, only {', '.join(found)}. Is it switched on?")
        print(f"Connected to {wanted} (found: {', '.join(found)})")
        self._attys = self._scan.getAttysComm(found.index(wanted))
        self._attys.setAdc_samplingrate_index(pyattyscomm.AttysComm.ADC_RATE_250HZ)

        samples = self.samples = queue.Queue()
        ch1 = pyattyscomm.AttysComm.INDEX_Analogue_channel_1
        ch2 = pyattyscomm.AttysComm.INDEX_Analogue_channel_2
        acc = (pyattyscomm.AttysComm.INDEX_Acceleration_X,
               pyattyscomm.AttysComm.INDEX_Acceleration_Y,
               pyattyscomm.AttysComm.INDEX_Acceleration_Z) if motion else ()

        class Callback(pyattyscomm.SampleCallback):
            def hasSample(self, t, data):
                samples.put((t, data[ch1], data[ch2], *(data[i] for i in acc)))

        self._callback = Callback()
        pyattyscomm.connectCallback(self._attys, self._callback)

    def start(self):
        self._attys.start()

    def stop(self):
        self._attys.quit()
        self._attys.closeSocket()
