### Focus Trainer
A realtime drowsiness detector. It records vertical EOG (eye movement and blink potentials) with an Attys board at 250Hz, filters it sample by sample with a chain of 2nd-order IIR filters, and raises an alarm (beep + red background) when the eyes stay closed for too long.

#### Running
Run every command from this folder (`focus_trainer/`), as a module with `-m`. Python 3, packages in `requirements.txt`.

| What | Command |
|---|---|
| Live plot, Attys board | `python -m focus.realtime.r_plot` |
| Live plot, replay a recording | `python -m focus.realtime.r_plot signal/eog1.tsv` |
| Console stream (rate + backlog) | `python -m focus.realtime.stream signal/eog1.tsv` |
| Focus detector with plots, sound and guided test | `python -m focus.realtime.live` |
| Focus detector on a recording | `python -m focus.realtime.monitor FILE.tsv --fast` |
| Unit tests | `python -m pytest` |
| Experiment 5 (SOS vs tf) | `python -m focus.analysis.sos_vs_tf` |
| Recording plots | `python -m focus.main` |

#### Layout
- `focus/iir/`: `IIR1`, `IIR2`, `IIRChain` (`iir.py`) and the filter designs (`design.py`)
- `focus/realtime/`: sample sources (`acquisition.py`), per-sample processing (`pipeline.py`), live plot (`r_plot.py`), console stream (`stream.py`), focus detector (`detector.py`, `monitor.py`, `live.py`, `alert.py`)
- `focus/analysis/`: offline experiments
- `tests/`: unit tests
- `signal/`: recordings, `plots/`: figures

Imports always start with `focus.` (e.g. `from focus.iir.iir import IIRChain`).
