# Lab Book: Focus Trainer (Blink EOG Drowsiness Detector)

---

## Part 1: Problem, Setup, Filter Design

### Recordings
| File | Date | Subject | Task | Length (s) | Notes (gaps, artefacts) |
|---|---|---|---|---|---|
| | | | | | |

### Experiment 1: Raw spectrum
- 95% of blink power below: Hz
- 50Hz amplitude: µV
- Drift over 60s: µV
- Figure:

### Experiment 2: Highpass cutoff vs closure duration
Theory: τ = 1/(2π·f_c)

| f_c (Hz) | τ predicted (s) | 0.5s error (%) | 1s error (%) | 2s error (%) | 3s error (%) |
|---|---|---|---|---|---|
| 0.05 | | | | | |
| 0.1 | | | | | |
| 0.3 | | | | | |
| 1 | | | | | |

### Experiment 3: Lowpass family
| Filter | Order | f_c (Hz) | Overshoot (%) | Group delay at 1Hz (ms) | Duration error (%) |
|---|---|---|---|---|---|
| Butterworth | | | | | |
| Bessel | | | | | |

### Experiment 4: 50Hz notch
Theory: -3dB bandwidth ≈ (1 - r)·fs/π

| r | Bandwidth predicted (Hz) | Bandwidth measured (Hz) | Settling time (s) |
|---|---|---|---|
| 0.9 | | | |
| 0.98 | | | |
| 0.995 | | | |

- Lowpass attenuation at 50Hz, predicted: dB, measured: dB
- Notch kept / removed because:

### Final filter design
| Filter | Type | Order | Cutoff (Hz) | Why |
|---|---|---|---|---|
| | | | | |

SOS coefficients:
```
```

### Setup photos + dataflow diagram
-

---

## Part 2: IIR Class, Unit Tests, Benchmarks

### Class design decisions
- Biquad form used in the chain (DF-I / DF-II) and why:
- Constructor order `(b0, b1, b2, a1, a2)`, a0 = 1 assumed because:

### Test 1: Hand-worked impulse response
Test biquad: b0, b1, b2 = 0.2, 0.3, 0.1; a1, a2 = -1.2, 0.5
Why these values: 
1. They produce a stable impulse response with poles at $0.6 \pm 0.37j$, so $r = \sqrt{0.5} = 0.707 < 1$. 
2. Non-zero values so all five terms are tested
3. All unique values to ensure variables are not swapped in the code
4. Mixed positive and negative values catch sign errors.
5. Complex poles which means the output will swing rather than just decaying. 

| n | Working | y(n) by hand | IIR1 | IIR2 |
|---|---|---|---|---|
| 0 | 0.2 * 1 | 0.2 | | |
| 1 | 0.3 * 1 + 1.2 * 0.2 | 0.54 | | |
| 2 | 0.1 * 1 + 1.2 * 0.54 - 0.5 * 0.2 | 0.648| | |
| 3 | 1.2 * 0.648 - 0.5 * 0.54 | 0.5076 | | |
| 4 | 1.2 * 0.5076 - 0.5 * 0.648| 0.28512| | |

### Test 2: Stability
| Filter | Section | a2 | Pole radius r | Samples to 1% | Pass |
|---|---|---|---|---|---|
| | | | | | |

- Negative control (r = ): output grew to after samples

### Test 3: Step → DC gain
| Filter | Expected | Measured | Samples run |
|---|---|---|---|
| | | | |

### Test 4: Chain vs sosfilt
| Filter | Max error | Input |
|---|---|---|
| | | |

### Test 5: Sine gain vs sosfreqz
| f (Hz) | Expected (dB) | Measured (dB) | Error (dB) |
|---|---|---|---|
| | | | |

### Experiment 5: Why SOS
- Single tf `a` coefficients:
- Max pole radius, tf vs SOS:
- float32 vs float64:
- Figure:

### Experiment 7: Benchmark
Python version: ; CPU: ; runs × samples:

| Implementation | ns/sample (mean ± sd) | Notes |
|---|---|---|
| | | |

- Winner and why:

---

## Part 3: Timing Check + Pipeline Optimisation

### Experiment 8: Callback timing
| Metric | Value | % of 4000µs budget |
|---|---|---|
| Mean (µs) | | |
| 99th percentile (µs) | | |
| Max (µs) | | |

- Measured fs: Hz ± Hz
- Stress test (`--slow`): delay injected, warning fired? Screenshot:

### Pipeline optimisation
| Change | Callback time before (µs) | After (µs) |
|---|---|---|
| | | |

### Replay mode
- Command:
- Tested on a clean machine? Date:

---

## Part 4: Results, Demo, Critical Analysis

### Detection logic
- Threshold (calibration method + value):
- Hysteresis:
- Duration rule: s; gap rule: s

### Experiment 6: Detection performance
| Subject | Closure (s) | Hits / trials | Sensitivity (%) |
|---|---|---|---|
| | 0.5 | | |
| | 1 | | |
| | 2 | | |
| | 3 | | |

| Subject | Condition | Minutes | False alarms | Per minute | Cause |
|---|---|---|---|---|---|
| | Rest | | | | |
| | Screen task | | | | |
| | Artefacts | | | | |

- Alarm latency: measured s; theory minimum (duration threshold + group delay) s

### Raw vs filtered
- Drift before/after: µV → µV
- Noise floor before/after: µV → µV
- SNR (blink peak vs noise): dB
- Figure:

### YouTube clip
- Link:
- Date filmed:

### Critical analysis notes
-
