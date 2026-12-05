### Focus Trainer
A realtime drowsiness detector. It records vertical EOG (eye movement and blink potentials) with an Attys board at 250Hz, filters it sample by sample with a chain of 2nd-order IIR filters, and raises an alarm (beep + red background) when the eyes stay closed, the driver looks down, or the head tilts (measured by the Attys accelerometer).

#### Running
Run every command from this folder (`focus_trainer/`), as a module with `-m`. Python 3, packages in `requirements.txt`.

| What | Command |
|---|---|
| Live plot, Attys board | `python -m focus.realtime.r_plot` |
| Live plot, replay a recording | `python -m focus.realtime.r_plot signal/eog1.tsv` |
| Console stream (rate + backlog) | `python -m focus.realtime.stream signal/eog1.tsv` |
| Driver monitor with alarm, Attys on the head | `python -m focus.realtime.drive` |
| Driver monitor, guided eye-closure and head-nod test | `python -m focus.realtime.drive --test` |
| Driver monitor, list the alarms in a recording | `python -m focus.realtime.drive --report FILE.tsv` |
| Sound check | `python -m focus.realtime.drive --sound-check` |
| Use another Attys board | `ATTYS=GN-ATTYS2-XXXX python -m focus.realtime.drive` |
| Unit tests | `python -m pytest` |
| Experiment 5 (SOS vs tf) | `python -m focus.analysis.sos_vs_tf` |
| Recording plots | `python -m focus.main` |

#### Layout
- `focus/iir/`: `IIR1`, `IIR2`, `IIRChain` (`iir.py`) and the filter designs (`design.py`)
- `focus/realtime/`: sample sources (`acquisition.py`), per-sample processing (`pipeline.py`), live plot (`r_plot.py`), console stream (`stream.py`), driver rules (`detector.py`), driver window and alarm (`drive.py`)
- `focus/analysis/`: offline experiments
- `tests/`: unit tests
- `signal/`: recordings, `plots/`: figures

Imports always start with `focus.` (e.g. `from focus.iir.iir import IIRChain`).
