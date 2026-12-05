# Lab Book: Focus Trainer (Blink EOG Drowsiness Detector)

---

## Part 1: Problem, Setup, Filter Design

### Recordings
| File | Date | Subject | Task | Length (s) | Notes (gaps, artefacts) |
|---|---|---|---|---|---|
| | | | | | |

### Experiment 1: Raw spectrum
Code: `focus/analysis/drift.py` (run `env/bin/python -m focus.analysis.drift` from the project folder). Recording: `signal/attys-test.tsv` (303.6 s). Power per bin ∝ amplitude² from `spectrum()` (mean removed); fractions are of the total power. Bands are lo < f ≤ hi.

| Quantity | Value |
|---|---|
| Δf, `eog1` vs `attys-test` | 0.104 Hz vs 0.0033 Hz |
| Power below 0.1 Hz (drift) | 65.2% |
| Power 45–55 Hz (mains) | 26.1% |
| 95% of all power below | 50.15 Hz (mains dominates, not useful) |
| 95% of eye movement power (0.1–45 Hz) below | **3.23 Hz** |
| 10 Hz lowpass at 3.1 Hz / 50 Hz | −0.00036 dB / −60.8 dB (ratio 0.000914) |
| Mains peak, raw → after 10 Hz lowpass | 137.6 µV at 50.14 Hz → 0.13 µV |
| 20 Hz lowpass at 3.1 Hz / 50 Hz, mains left | −1.2e-06 dB / −36.1 dB, 2.15 µV |

- Why `attys-test`, not `eog1`: `eog1` lasts 9.6 s, so its bins are 0.104 Hz apart and any drift slower than ~0.05 Hz falls into the DC bin, which is removed with the mean. `attys-test` puts 30 bins below 0.1 Hz.
- 95% band starts at the highpass cutoff (0.1 Hz) because everything above it reaches the lowpass. Starting at 1.5 Hz instead gives 8.8 Hz: 0.1–1.5 Hz holds 6.8× the power of 1.5–9 Hz, and closures (a 2 s pulse keeps most of its energy below 1/T = 0.5 Hz) sit there.
- 95% of all power (50.15 Hz) is pushed up by mains, so drift and mains are left out to describe the eye movement.
- Mains is not exactly 50.000 Hz: the single bin at 50.000 Hz is 0.76 µV; the five largest bins are all at 50.13–50.15 Hz.
- Lowpass at 10 Hz: 95% edge (3.2 Hz) is far below the −3 dB point, so blinks lose 0.00036 dB. A cutoff at 3.1 Hz would leave 71% amplitude at the blink edge.
- 10 vs 20 Hz: no difference for blinks (~0.0004 dB at 3.1 Hz); 10 Hz gives ~17× more mains reduction (0.13 vs 2.15 µV) and removes more muscle noise. Cost of a lower cutoff: more group delay (Experiment 3).
- Notch: mains carries 26% of the raw power, so it must be attenuated; the 10 Hz lowpass already gives −60.8 dB at 50 Hz (0.13 µV left vs blinks of hundreds of µV), so a separate notch is redundant.
- Measured −60.8 dB beats the analogue rule of thumb 4·20·log10(50/10) ≈ 56 dB because `butter` uses the bilinear transform, which compresses the frequency axis towards Nyquist.
- Drift over 60 s in µV: not measured yet (only the power fraction).
- Figure: `plots/eog1_time.svg`, `plots/eog1_spectrum.svg` are from `eog1`, not `attys-test`.

### Experiment 2: Highpass cutoff vs closure duration
Theory: τ = 1/(2π·f_c)

| f_c (Hz) | τ predicted (s) | 0.5s error (%) | 1s error (%) | 2s error (%) | 3s error (%) |
|---|---|---|---|---|---|
| 0.05 | | | | | |
| 0.1 | | | | | |
| 0.3 | | | | | |
| 1 | | | | | |

Step response of the implemented 4th-order highpass (`env/bin/python -m focus.analysis.highpass_step`, 5 Dec). No closure recordings yet, so this is the prediction from the real filter, not a measurement on EOG.

| f_c (Hz) | τ (s) | 1st order left at 1 s | 4th order halves (s) | Crosses zero (s) | Lowest | Settles to 1% (s) |
|---|---|---|---|---|---|---|
| 0.05 | 3.18 | 73% | 0.70 | 1.78 | −0.35 | 37.0 |
| 0.1 | 1.59 | 53% | 0.35 | 0.89 | −0.35 | 18.5 |
| 1 | 0.16 | 0% | 0.04 | 0.09 | −0.35 | 1.9 |

- τ = 1/(2π·f_c) only describes a 1st-order highpass. The 4th order halves a step ~3× sooner and undershoots, so at 0.1 Hz a 1 s closure is already past zero: closures > ~0.9 s show as an onset pulse and an opposite offset pulse.
- Fine for the detector (busy fraction of |y| > 100 µV in 5 s), which does not measure closure duration.
- 0.05 Hz: poles twice as close to z = 1, settling 37.0 s vs 18.5 s (measured, exactly 2×).

### Experiment 3: Lowpass family
| Filter | Order | f_c (Hz) | Overshoot (%) | Group delay at 1Hz (ms) | Duration error (%) |
|---|---|---|---|---|---|
| Butterworth | | | | | |
| Bessel | | | | | |

All 4th order, from `env/bin/python -m focus.analysis.lowpass` (5 Dec):

| Filter | f_c (Hz) | Overshoot (%) | Group delay at 1 Hz (ms) | 50 Hz (dB) | Mains left (µV) |
|---|---|---|---|---|---|
| Butterworth (chosen) | 10 | 11.0 | 41.5 | −60.8 | 0.13 |
| Butterworth | 20 | 11.4 | 20.4 | −36.1 | 2.15 |
| Bessel (`norm="mag"`, −3 dB at 10 Hz) | 10 | 1.0 | 33.5 | −46.7 | 0.64 |

- Both 10 Hz designs work for the detector; Butterworth kept for 14 dB more mains attenuation. 41.5 ms delay is small next to the 3 s `ALERT_AFTER_S`.
- No closure trials, so duration error not measured.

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
- Biquad form used in the chain (DF-I / DF-II) and why: DF-II (`IIR2`; the chain now defaults to `OptimisedIIR2`, the same DF-II maths made 2.3× faster, see Experiment 7). Two state variables (`w1`, `w2`) instead of four, so less work per sample. Same output as DF-I: max |IIR1 − IIR2| = 5.6e-17 over 100 samples (one unit in the last digit). DF-II's middle node `w` can get large (poles before zeros), but that only overflows in fixed point; float64 goes to ~1e308.
- Constructor order `(b0, b1, b2, a1, a2)`, a0 = 1 assumed because: `butter`/`bessel` always return SOS rows with a0 = 1. a0 divides every coefficient, so ignoring a0 ≠ 1 moves the poles, not just the gain: HP section 1 written with a0 = 2 puts a pole at |z| = 3.41. Guard needed before the hand-designed notch goes in.
- Tests: `tests/test_iir.py`, run with `env/bin/python -m pytest` from the project folder. 18 passed.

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
| 0 | 0.2 * 1 | 0.2 | 0.2 | 0.2 |
| 1 | 0.3 * 1 + 1.2 * 0.2 | 0.54 | 0.54 | 0.54 |
| 2 | 0.1 * 1 + 1.2 * 0.54 - 0.5 * 0.2 | 0.648| 0.648 | 0.648 |
| 3 | 1.2 * 0.648 - 0.5 * 0.54 | 0.5076 | 0.5075999999999999 | 0.5075999999999999 |
| 4 | 1.2 * 0.5076 - 0.5 * 0.648| 0.28512| 0.2851199999999999 | 0.28511999999999993 |

- Pass: both match the hand values to `rtol=1e-12`. The last-digit differences are float64 rounding (eps ≈ 2.2e-16).
- Input is the impulse [1, 0, 0, 0, 0], not the previous outputs: the feedback is internal (`y1`/`w1`).

### Test 2: Stability
Pole check: `max |np.roots(row[3:])| < 1` per SOS row (not √a2, which is wrong for real poles, e.g. odd orders: `butter(3, ...)` has a real pole at 0.776 with a2 = 0).

| Filter | Section | a2 | Pole radius r | Samples to 1% | Pass |
|---|---|---|---|---|---|
| Lowpass 10 Hz | 0 | 0.626334 | 0.791413 | 20 (0.08 s) | ✅ |
| Lowpass 10 Hz | 1 | 0.826201 | 0.908956 | 49 (0.20 s) | ✅ |
| Highpass 0.1 Hz | 0 | 0.995367 | 0.997681 | 1984 (7.9 s) | ✅ |
| Highpass 0.1 Hz | 1 | 0.998078 | 0.999039 | 4789 (19.2 s) | ✅ |

Samples to 1% = ln 0.01 / ln r. Worst pole is 0.001 from the unit circle.

Decay check (behaviour, runs `IIRChain`): impulse, N = 30,000; max |h| in second half < 1% of max |h| in first half (n = 0 skipped: h(0) = b0 is the direct path, not the poles). Halves are longer than the gap between zero crossings (~1,000–1,400 samples), so each contains a peak. HP late/early = 1.1e-7.
- 4,800 samples was not enough: r = 1.0 and r = 1.0001 versions of HP section 1 passed (late/early 0.25, 0.38). Window needs N ≳ 1/(1 − r).
- Negative control (r = 1.1, a2 = 1.21): output grew to 2.9e82 after 2000 samples (late/early 3.0e41). Fails the decay check and the pole check, as it should. N = 2000 so it doesn't overflow to NaN (comparisons with NaN are always False).

### Test 3: Step → DC gain
Expected = H(1) = Σb / (1 + a1 + a2), product over sections.

| Filter | Expected | Measured | Samples run |
|---|---|---|---|
| Lowpass 10 Hz | 1 | 0.999999999999999 (worst error over last quarter 1.0e-15) | 30,000 |
| Highpass 0.1 Hz | 0 | −2.2e-13 (worst error over last quarter 2.5e-10) | 30,000 |

- HP sections have b = [1, −2, 1] × gain: two zeros at z = 1, so H(1) = 0 exactly.
- LP section DC gains are 0.0143 and 69.7 (SciPy puts the overall gain in section 0); only the product is 1.
- Step response: LP overshoots to 1.110 (11%, complex poles ring), settles in ~50 samples. HP passes the edge (y(0) = 0.997), undershoots to −0.35, takes ~20,000 samples to reach 1e-9.
- Tolerance 1e-9 absolute (rtol is useless when the target is 0).

### Test 4: Chain vs sosfilt
| Filter | Max error | Input |
|---|---|---|
| Lowpass 10 Hz | 2.7e-15 | 5000 samples white noise, `default_rng(0)` |
| Highpass 0.1 Hz | 3.8e-12 | same |

- Tolerance `atol=1e-10` (noise crosses 0, so rtol alone fails there).
- Mutation check: b1 ↔ b2 swapped gives error 0.085 (LP), 47,413 (HP), so caught. Sections in reverse order gives 2.9e-15 / 4.7e-12, not caught, correctly: H0·H1 = H1·H0 in floating point.
- HP error ~1000× LP: rounding errors persist ~1/(1 − r) samples (11 for LP, ~1,040 for HP).

### Test 5: Sine gain vs sosfreqz
Lowpass 10 Hz only (a 0.1 Hz HP test sine has a 10 s period and a ~20 s transient). 5 s sine, first 4 s skipped (transient to 1% takes ~48 samples; 1% left would be 0.086 dB), amplitude from RMS × √2 over the last 1 s (whole periods). `max()` was off by up to 0.07 dB at 10 Hz (25 samples per period, crest between samples).

| f (Hz) | Expected (dB) | Measured (dB) | Error (dB) |
|---|---|---|---|
| 2 (passband) | −0.0000 | −0.0000 | 9.6e-15 |
| 10 (cutoff) | −3.0103 | −3.0103 | −9.8e-15 |
| 30 (stopband) | −39.6894 | −39.6894 | 1.1e-13 |

Spec tolerance ±0.1 dB (`atol=0.1`). Rule of thumb n·20·log10(f/fc) predicts −38.2 dB at 30 Hz; bilinear transform gives slightly more.

### Test 6: Chain = product of sections
Impulse through section 0 alone (h0), section 1 alone (h1), and the chain (h), N = 2^15.

| Check | LP max error | HP max error |
|---|---|---|
| Time: h vs `convolve(h0, h1)[:N]` | 8.3e-17 | 5.9e-14 |
| Frequency: `rfft(h)` vs `rfft(h0)·rfft(h1)` | 1.2e-15 | 2.2e-12 |

- `[:N]` is exact for any N (causal: the first N outputs only use the first N samples). The FFT version needs the tail gone: HP error 0.35 at N = 512, 1.3e-7 at 2^14, 2.2e-12 at 2^15 (rounding floor).
- Mutation check: a "parallel" chain (outputs added) passes a swap-order check but fails this one (error 10.7 LP).
- Tolerance `atol=1e-10` for both.

### Experiment 5: Why SOS
Code: `focus/analysis/sos_vs_tf.py` (run `env/bin/python -m focus.analysis.sos_vs_tf` from the project folder). Same 4th-order 0.1 Hz highpass stored as one transfer function (`b, a`) vs SOS; coefficients rounded to float32, arithmetic float64.
- Single tf `a` coefficients: [1, −3.9934325, 5.98031905, −3.98034057, 0.99345402], close to (1 − z⁻¹)⁴ = [1, −4, 6, −4, 1] because all four poles are 0.0025 from z = 1 (2π·0.1/250 = 0.00251, measured 0.00251 for every pole; the closest is 0.001 inside the unit circle, r = 0.99904). A(1) = Σa = 7.97377306974 − 7.97377306970 = 3.98e-11 (product of the pole distances to z = 1: 0.00251⁴ = 3.97e-11): 11 digits cancel.
- Max pole radius, tf vs SOS: float64 0.999038678 vs 0.999038675.
- float32 vs float64: tf 1.009409193 (unstable) vs SOS 0.999038681 (unchanged). float32 step near 4–8 is ~5e-7, bigger than A(1); a 4-pole cluster moves by ~δ^(1/4). SOS radius = √a2 from one coefficient, no cancellation.
- Rounding to d decimals (max r, tf / SOS): 3: 1.0498 / 1.000000; 4: 1.0714 / 1.000000; 5: 1.0086 / 0.999040; 6: 1.0027 / 0.999039; 7: 0.99999999 / 0.999039; 8: 0.99999996 / 0.999039; 9: 1.00000002 / 0.999039. tf lands inside or outside by luck; even "stable" it isn't the designed filter.
- Fixed point (Lecture 17, ×2^q): tf needs > 30 bits; SOS needs ~20 (at q = 14 HP section 0 rounds to 1 + a1 + a2 = 0, a pole exactly at z = 1).
- Figure: `plots/sos_vs_tf.svg`, |h(n)| on a log axis over 20 s: SOS decays as designed, tf with float32 coefficients grows to ~1e18.

### Experiment 7: Benchmark
Python version: 3.14.7; CPU: Apple Silicon (arm); runs × samples: 20 × 10⁵, through the full chain (highpass + lowpass, 4 biquads), one sample at a time. Script: `env/bin/python -m focus.analysis.benchmark`

Raw readings (each run benchmarked all three classes; summarised in the table below):

1. Float Optimisation
DF-I: 1428 ± 52 ns/sample
DF-II: 1403 ± 39 ns/sample
DF-II optimised: 623 ± 17 ns/sample
3.14.7 arm

2. Slots optimisation
DF-I: 1442 ± 43 ns/sample
DF-II: 1392 ± 38 ns/sample
DF-II optimised: 611 ± 28 ns/sample
3.14.7 arm

3. Local variables
DF-I: 1442 ± 67 ns/sample
DF-II: 1415 ± 49 ns/sample
DF-II optimised: 610 ± 22 ns/sample
3.14.7 arm

| Implementation | ns/sample (mean ± sd) | Notes |
|---|---|---|
| DF-I (`IIR1`) | 1428 ± 52 | Baseline. Runs 2–3: 1442 ± 43, 1442 ± 67 |
| DF-II (`IIR2`) | 1403 ± 39 | Within ± of DF-I. Runs 2–3: 1392 ± 38, 1415 ± 49 |
| `OptimisedIIR2`: + float coefficients | 623 ± 17 | 2.3× faster than `IIR2` |
| + `__slots__` | 611 ± 28 | Within ± of previous step |
| + local `w1`, `w2` | 610 ± 22 | Within ± of previous step. Final version: 2.3× faster than `IIR2` (1415 / 610) |

- One multiply, from the same script (4 Dec): `numpy.float64 * float` 48 ns vs `float * float` 30 ns, so ~18 ns extra per operation. Includes the lambda call, so only the difference matters. 9 operations per section × 4 sections × 18 ns ≈ 0.65 µs, close to the 0.78 µs saved by float coefficients.
- Winner and why:

---

## Part 3: Timing Check + Pipeline Optimisation

### Experiment 8: Callback timing
Run: `r_plot` (GUI running) replaying `signal/attys-test.tsv`, 75 897 samples = 303.6 s (5 min), every sample processed, no timestamp gaps. Time measured inside `Pipeline.handle_sample` with `perf_counter`. Analysis: `env/bin/python -m focus.analysis.timing`. Figure: `plots/timing_histogram.svg` (log–log histogram, budget line at 4000 µs).

| Metric | 5 min run (`attys-test.tsv`) | % of 4000µs budget | 9.6 s run (`eog1.tsv`) |
|---|---|---|---|
| Mean (µs) | 3.58 | 0.089 % | 3.00 |
| 99th percentile (µs) | 15.96 | 0.399 % | 15.34 |
| Max (µs) | 80.83 | 2.02 % | 35.33 |
| Samples over budget | 0 of 75 897 | | 0 of 2395 |

- Mean and 99th percentile agree between the short and long runs; the max grows with run length (more chances for an interruption).
- Max varies between runs: an earlier run on `eog1.tsv`, with the computer busy, gave mean 4.86, 99th percentile 21.6, max 1634 µs (41 % of budget). The max reflects OS scheduling / garbage collection / the replay thread, not our code, so the 99th percentile is the measure of our code and the max is the worst case seen. No sample exceeded the budget in either run.
- In the app, the mean (3.0–3.6 µs) is ~5–6× the isolated benchmark (0.61 µs, Experiment 7): the GUI and replay thread share the CPU and caches.
- Recording timestamps can't measure fs: attys-scope writes sample number ÷ 250, so every step is exactly 0.004 s. fs must be measured live in the program (`stream.py`).
- `eog2.tsv`: 25.6 s timestamp jump within 3199 samples. Paused recording or dropout? Check.
- Measured fs, replay (`stream.py signal/eog1.tsv`): 250.0 ± 0.1 Hz (n = 9 one-second windows), backlog 0 throughout. This shows the replay pacing and that the pipeline keeps up, not the hardware rate.
- Measured fs, replay (`stream.py signal/attys-test.tsv`): every one-second window 249.8–250.2 Hz over the first 36 s, backlog 0 throughout. Screenshot: `plots/replay_fs.png`. Full-run summary line: 250.0 ± 0.9 Hz (n = 302 one-second windows), i.e. the pipeline kept up for the whole 5 min (vs 163.5 ± 1.8 Hz with `--slow`).
- Measured fs, live Attys (`stream.py`, no file, Linux laptop, 62 s; raw output at the end of Part 3): summary line 245.1 ± 31.8 Hz (n = 62), but that includes start-up: window 1 = 0 Hz ("No samples in the last second" while the Attys starts streaming) and window 2 = 222.3 Hz (partial). Steady state (the 60 windows after those two): **249.6 ± 3.8 Hz (n = 60)**, range 240.3–259.8 Hz, no dropouts, backlog ≤ 6 samples (≤ 24 ms) and not growing. Mean is within 0.4 Hz of 250 (standard error 3.8/√60 = 0.5 Hz). The ± is 4× replay's 0.9 Hz because Bluetooth delivers samples in bursts, so a burst can land either side of a one-second boundary. Recalculated from the printed log (summary table under the raw output); confirm with a rerun of the fixed `stream.py`.
- Stress test (`stream.py signal/attys-test.tsv --slow`, `sleep(0.005)` inside the timed part of `handle_sample`): warning fired every 5 s as designed, 5.09–6.32 ms per sample vs the 4.0 ms budget (macOS rounds the 5 ms sleep up). Processing rate dropped to 161–165 Hz, so the backlog grew by ~87 samples/s (250 − 163): 87 → 2688 samples in 20 s, i.e. the output was 10.8 s behind real time (2688 × 4 ms) and still falling behind. Screenshot: `plots/stress_test_slow.png`. Full run summary: processed rate 163.5 ± 1.8 Hz (n = 143 one-second windows), so after 143 s about (250 − 163.5) × 143 ≈ 12 400 samples were queued, ≈ 49 s behind real time. The small sd shows the slowdown is steady, not occasional spikes: a sustained overload that the queue can't absorb.

### Pipeline optimisation
Run: `env/bin/python -m focus.analysis.pipeline_timing signal/attys-test.tsv` (75 897 samples, on screen, window 1000 × 600 as in `r_plot`, 180 timed frames).

| Change | Before | After | Gain |
|---|---|---|---|
| 1. Filter class `IIR2` → `OptimisedIIR2` (`handle_sample`) | 1.52 µs/sample (99th pct 5.00) | 0.73 µs/sample (99th pct 2.71) | 2.1×, saves 0.2 ms of CPU per second |
| 2. Redraw after every sample → every 30 ms (Qt timer, samples batched via the queue) | 250 redraws/s × 5.28 ms = 132 % of CPU time: can't keep up at all | 33 redraws/s × 5.28 ms = 18 % | 7.5× less drawing; the only change that decides whether the app works |
| 3. Plot data `deque` → NumPy ring buffer | 65.0 µs/frame = 1.2 % of a redraw | not done | Not worth it: would save ≤ 1.2 % of frame time |
| 4. Notch filter | | depends on Experiment 4 | One biquad ≈ 0.2 µs/sample, so decide on signal grounds, not speed |

- Total cost = cost per run × runs per second. Row 1 saves 0.79 µs × 250/s = 0.2 ms/s; row 2 saves (250 − 33) × 5.28 ms ≈ 1150 ms/s. Optimise the biggest cost first.
- A redraw (mean 5.28 ms, 99th pct 8.12 ms) takes longer than one sample interval (4 ms). That's fine because drawing is decoupled from sample arrival by the queue: during a slow frame ~1–2 samples wait and are processed next tick. The queue absorbs short spikes, but only if the average keeps up (18 % here). At 132 % the backlog would grow without limit, as in the `--slow` stress test.
- Headless run (Qt offscreen, software rendering) gave 2.84 ms/frame; on screen is 1.9× slower, so the on-screen figure is the one reported.

### Why checking fs is essential (DRAFT by Claude, rewrite in own words)
The filter coefficients never see Hz, only the cutoff as a fraction of fs. The lowpass is designed for f_c/fs = 10/250 = 0.04, so if the real sampling rate were 163 Hz the same coefficients would cut off at 0.04 × 163 = 6.5 Hz, and the 0.1 Hz highpass would move to 0.065 Hz. The detector has the same dependency: closure duration is counted in samples and converted with 1/fs, so a wrong fs scales every measured duration by fs_true/250, and duration is the feature that triggers the alarm. Dropped samples are worse than a constant offset, because the time base is broken only in places: `eog2.tsv` jumps by 25.6 s within 3199 samples, and the timestamps alone can't reveal a slowdown, since attys-scope writes them as sample number ÷ 250. Finally, a pipeline that is slower than the sampling interval doesn't fail visibly: it falls behind. With a 5 ms delay per sample (`--slow`) the program processed 163.5 ± 1.8 Hz against 250 Hz arriving, so after 143 s the output was ≈ 49 s behind real time, which makes a drowsiness alarm useless. Hence the runtime check: every sample's processing time is compared with 1/fs and a rate-limited warning is printed, and the processed rate and queue backlog are measured every second (250.0 ± 0.9 Hz, backlog 0 over 5 min in normal operation).

- Note: a slow *program* delays the output but doesn't change the filter's frequencies, because the samples are still 250 Hz apart in the data. Cutoffs only shift if the *hardware* rate differs from the design fs. Keep the two effects separate in the report.
- Writing Rules say no screenshots in the report: give the `--slow` result as a short terminal excerpt or a small table, not `plots/stress_test_slow.png`.

### Replay mode
- Command: `env/bin/python -m focus.realtime.r_plot signal/attys-test.tsv` (GUI) or `env/bin/python -m focus.realtime.stream signal/attys-test.tsv` (terminal). A file argument replays it at 250 Hz through the same `handle_sample` as live; no argument connects to the Attys. Add `--slow` for the stress test.
- Tested on a clean machine? Date:

❯ python -m focus.realtime.stream
Searching for the Attys...
Connected to Attys Board.
No samples in the last second
t=   0.89 s  ch1= -80.890 mV  ch2=   0.539 mV  rate=222.3 Hz  backlog=1
t=   1.91 s  ch1= -80.853 mV  ch2=   0.601 mV  rate=255.5 Hz  backlog=1
t=   2.90 s  ch1= -80.856 mV  ch2=   0.766 mV  rate=241.9 Hz  backlog=3
t=   3.94 s  ch1= -80.730 mV  ch2=  -0.985 mV  rate=251.5 Hz  backlog=1
t=   4.94 s  ch1= -80.511 mV  ch2=   3.863 mV  rate=249.2 Hz  backlog=1
t=   5.95 s  ch1= -81.173 mV  ch2=  -3.207 mV  rate=251.0 Hz  backlog=0
t=   6.95 s  ch1= -81.026 mV  ch2=  -3.237 mV  rate=249.2 Hz  backlog=1
t=   7.97 s  ch1= -80.547 mV  ch2=   1.641 mV  rate=249.3 Hz  backlog=1
t=   8.97 s  ch1= -80.766 mV  ch2=  -1.377 mV  rate=249.0 Hz  backlog=1
t=   9.98 s  ch1= -80.806 mV  ch2=   2.449 mV  rate=251.3 Hz  backlog=1
t=  10.99 s  ch1= -80.576 mV  ch2=   4.906 mV  rate=248.8 Hz  backlog=1
t=  12.00 s  ch1= -81.093 mV  ch2=  -3.656 mV  rate=248.9 Hz  backlog=1
t=  13.03 s  ch1= -80.855 mV  ch2=   1.594 mV  rate=250.3 Hz  backlog=3
t=  14.04 s  ch1= -81.155 mV  ch2=  -3.641 mV  rate=249.2 Hz  backlog=1
t=  15.06 s  ch1= -81.055 mV  ch2=  -3.460 mV  rate=250.5 Hz  backlog=0
t=  16.05 s  ch1= -81.242 mV  ch2=  -2.768 mV  rate=248.8 Hz  backlog=1
t=  17.03 s  ch1= -81.151 mV  ch2=  -3.273 mV  rate=244.0 Hz  backlog=3
t=  18.06 s  ch1= -80.650 mV  ch2=  -0.875 mV  rate=250.7 Hz  backlog=1
t=  19.07 s  ch1= -80.864 mV  ch2=  -2.663 mV  rate=253.7 Hz  backlog=1
t=  20.09 s  ch1= -81.049 mV  ch2=  -2.892 mV  rate=253.5 Hz  backlog=1
t=  21.05 s  ch1= -80.655 mV  ch2=  -0.900 mV  rate=240.3 Hz  backlog=1
t=  22.10 s  ch1= -80.681 mV  ch2=   1.833 mV  rate=254.8 Hz  backlog=2
t=  23.11 s  ch1= -80.926 mV  ch2=  -2.687 mV  rate=251.8 Hz  backlog=1
t=  24.11 s  ch1= -80.712 mV  ch2=  -1.946 mV  rate=249.9 Hz  backlog=1
t=  25.11 s  ch1= -80.734 mV  ch2=   0.806 mV  rate=250.3 Hz  backlog=2
t=  26.12 s  ch1= -80.697 mV  ch2=  -0.156 mV  rate=245.6 Hz  backlog=0
t=  27.14 s  ch1= -80.614 mV  ch2=  -0.070 mV  rate=249.1 Hz  backlog=1
t=  28.16 s  ch1= -80.621 mV  ch2=  -0.204 mV  rate=253.6 Hz  backlog=1
t=  29.15 s  ch1= -80.624 mV  ch2=   0.258 mV  rate=245.6 Hz  backlog=1
t=  30.16 s  ch1= -80.671 mV  ch2=  -0.150 mV  rate=250.8 Hz  backlog=1
t=  31.17 s  ch1= -80.828 mV  ch2=  -0.222 mV  rate=248.8 Hz  backlog=1
t=  32.16 s  ch1= -80.735 mV  ch2=   1.638 mV  rate=246.9 Hz  backlog=1
t=  33.19 s  ch1= -80.708 mV  ch2=   0.538 mV  rate=252.5 Hz  backlog=1
t=  34.18 s  ch1= -80.651 mV  ch2=  -0.036 mV  rate=248.0 Hz  backlog=2
t=  35.15 s  ch1= -80.155 mV  ch2=   0.387 mV  rate=240.5 Hz  backlog=6
t=  36.19 s  ch1= -80.693 mV  ch2=   0.194 mV  rate=259.8 Hz  backlog=1
t=  37.18 s  ch1= -80.642 mV  ch2=  -0.556 mV  rate=247.7 Hz  backlog=0
t=  38.19 s  ch1= -80.609 mV  ch2=  -0.862 mV  rate=246.6 Hz  backlog=2
t=  39.21 s  ch1= -80.678 mV  ch2=   0.147 mV  rate=255.7 Hz  backlog=1
t=  40.23 s  ch1= -80.605 mV  ch2=  -0.821 mV  rate=249.2 Hz  backlog=2
t=  41.24 s  ch1= -80.594 mV  ch2=   2.475 mV  rate=248.3 Hz  backlog=2
t=  42.24 s  ch1= -80.568 mV  ch2=  -0.441 mV  rate=249.8 Hz  backlog=1
t=  43.26 s  ch1= -80.620 mV  ch2=  -1.725 mV  rate=250.0 Hz  backlog=1
t=  44.25 s  ch1= -80.614 mV  ch2=  -0.287 mV  rate=247.0 Hz  backlog=2
t=  45.26 s  ch1= -80.164 mV  ch2=  -0.372 mV  rate=250.8 Hz  backlog=1
t=  46.26 s  ch1= -80.564 mV  ch2=  -0.730 mV  rate=249.2 Hz  backlog=1
t=  47.28 s  ch1= -80.594 mV  ch2=  -0.689 mV  rate=250.7 Hz  backlog=1
t=  48.27 s  ch1= -80.573 mV  ch2=  -0.455 mV  rate=248.2 Hz  backlog=2
t=  49.30 s  ch1= -80.521 mV  ch2=   0.211 mV  rate=250.6 Hz  backlog=0
t=  50.29 s  ch1= -80.602 mV  ch2=  -0.193 mV  rate=243.8 Hz  backlog=3
t=  51.32 s  ch1= -80.559 mV  ch2=   0.323 mV  rate=256.0 Hz  backlog=1
t=  52.34 s  ch1= -80.563 mV  ch2=   0.110 mV  rate=253.5 Hz  backlog=1
t=  53.32 s  ch1= -80.565 mV  ch2=  -0.130 mV  rate=245.3 Hz  backlog=1
t=  54.33 s  ch1= -80.536 mV  ch2=  -0.082 mV  rate=249.5 Hz  backlog=1
t=  55.34 s  ch1= -80.555 mV  ch2=   0.110 mV  rate=246.9 Hz  backlog=3
t=  56.36 s  ch1= -80.560 mV  ch2=  -0.417 mV  rate=255.8 Hz  backlog=1
t=  57.34 s  ch1= -80.539 mV  ch2=   1.856 mV  rate=242.5 Hz  backlog=1
t=  58.36 s  ch1= -80.569 mV  ch2=  -0.351 mV  rate=252.2 Hz  backlog=1
t=  59.37 s  ch1= -80.526 mV  ch2=   0.154 mV  rate=246.6 Hz  backlog=3
t=  60.40 s  ch1= -80.543 mV  ch2=  -0.468 mV  rate=253.0 Hz  backlog=1
t=  61.41 s  ch1= -80.446 mV  ch2=   0.308 mV  rate=251.7 Hz  backlog=1
^CMeasured fs: 245.1 ± 31.8 Hz (n = 62 one-second windows)

**Recalculated summary (from the `rate=` and `backlog=` lines of the log above, 3 Dec):**

| | Value |
|---|---|
| Windows in the log | 62 = 1 start-up "No samples" (0 Hz) + 1 partial start-up (222.3 Hz) + 60 steady |
| **Measured fs, steady state** | **249.6 ± 3.8 Hz (n = 60 one-second windows)** |
| Range | 240.3–259.8 Hz |
| Standard error of the mean | 3.8 / √60 = 0.5 Hz, so 250 Hz is within 1 SE |
| Dropouts after start-up | 0 |
| Max backlog | 6 samples (24 ms), not growing |

- The printed 245.1 ± 31.8 Hz is wrong because the first window started at connect, before the Attys streamed. `stream.py` now starts the windows at the first sample (changed 3 Dec), so the next live run's summary line should match the steady-state figure directly. **To do: rerun 60 s live with the fixed `stream.py` and record its summary line here.**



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
