"""
Sounds: alert.mp3 when you are procrastinating, and a short tone for test instructions.
"""
import math
import os
import shutil
import struct
import subprocess
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALERT_FILE = os.path.join(ROOT, "alert.mp3")
CUE_FILE = os.path.join(tempfile.gettempdir(), "focus_cue.wav")

_playing = []
_alert = None


def alert():
    """Plays alert.mp3 without waiting, so sampling carries on."""
    global _alert
    if not os.path.exists(ALERT_FILE):
        print(f"\aMissing sound file: {ALERT_FILE}", flush=True)
        return
    _alert = _play(ALERT_FILE)


def silence():
    """Cuts the alert short, for when you are back on task."""
    global _alert
    if _alert is not None:
        _alert.terminate()
        _alert = None


def cue():
    """One short high tone: move on to the next instruction."""
    rate = 44100
    with wave.open(CUE_FILE, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(b"".join(
            struct.pack("<h", int(12000 * math.sin(2 * math.pi * 1320 * i / rate)))
            for i in range(int(rate * 0.15))))
    _play(CUE_FILE)


def stop():
    """Silences anything still playing."""
    for process in _playing:
        process.terminate()
    _playing.clear()


def _play(path):
    for player in ("pw-play", "paplay"):
        if shutil.which(player):
            _playing[:] = [p for p in _playing if p.poll() is None]
            process = subprocess.Popen(
                [player, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            _playing.append(process)
            return process
    print("\a", end="", flush=True)
    return None


if __name__ == "__main__":
    import time
    cue()
    time.sleep(0.5)
    alert()
    time.sleep(12)
