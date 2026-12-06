# Focus Trainer: EOG driver-alertness monitor

Raises an alarm when the eyes stay closed for 1.5 s, the wearer looks down for
2 s, or the head tilts more than 20° for 1 s. It uses an Attys board: vertical
EOG on channel 1, and the board's accelerometer for head tilt. Every sample is
filtered as it arrives by our own IIR filter classes.

Run every command from this folder (`focus_trainer/`).

## Install (Python 3.10 or newer)

    python -m venv env
    source env/bin/activate
    pip install -r requirements.txt

The live board needs Linux, because `pyattyscomm` only installs there. On
macOS or Windows, install everything else instead; replaying a recording and
the tests still work:

    pip install numpy scipy matplotlib pyqtgraph PyQt6 pytest

## Try it without a board

    python main.py signal/attys-test.tsv

This replays our 5 min recording in real time, with the live plots and alarm.
To list the alarms without opening a window:

    python main.py --report signal/attys-test.tsv

## Run the tests

    python -m pytest

## With the Attys board (Linux)

1. Electrodes above and below the right eye on channel 1, ground behind the ear.
2. Board on a headband. Switch it on and close attys-scope.
3. Run `python main.py`
4. Sit still for 5 s, then look ahead with your head straight for 5 s while it calibrates.

Other options: `--mute` (no sound), `--sound-check` (play the alarm and exit),
`--test` (guided eye-closure and head-nod test, scored at the end).
To use a different board: `ATTYS=GN-ATTYS2-XXXX python main.py`.
Each live session is saved to `~/Documents/drive-HHMMSS.tsv`.

## Reproduce the report

| Report section | Command |
|---|---|
| 1.3 Raw signal: figures | `python -m focus.analysis.raw_plots` |
| 1.3 Raw signal: drift and mains | `python -m focus.analysis.drift` |
| 1.4 Highpass cutoff | `python -m focus.analysis.highpass_step` |
| 1.5 Lowpass cutoff, 1.6 accelerometer filter | `python -m focus.analysis.lowpass` |
| 1.6 Final filter design | `python -m focus.analysis.combined_response` |
| 2.2 Unit tests | `python -m pytest` |
| 2.3 Why second-order sections | `python -m focus.analysis.sos_vs_tf` |
| 2.4 Benchmark | `python -m focus.analysis.benchmark` |
| 3.2 Time per sample (run the first, close the window, then the second) | `python -m focus.realtime.r_plot signal/attys-test.tsv`, then `python -m focus.analysis.timing` |
| 3.2 Sampling rate and backlog (add `--slow` for the stress test) | `python -m focus.realtime.stream signal/attys-test.tsv` |
| 3.4 Pipeline optimisation | `python -m focus.analysis.pipeline_timing signal/attys-test.tsv` |
| 4 Alarms in the recording | `python main.py --report signal/attys-test.tsv` |

## Files

| Path | Contents |
|---|---|
| `main.py` | the realtime application (runs `focus/realtime/drive.py`) |
| `report.pdf` | our report |
| `focus/iir/` | IIR filter classes (`iir.py`) and the filter designs (`design.py`) |
| `focus/realtime/` | board and replay input, detector (`detector.py`), driver monitor window (`drive.py`), live plot and console stream |
| `focus/analysis/` | scripts behind the report's numbers and figures |
| `tests/` | unit tests |
| `signal/` | recordings: `attys-test.tsv` (5 min) and `eog1.tsv` (9.6 s) |
| `plots/` | empty; the analysis scripts write their figures here |
