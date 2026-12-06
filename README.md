# Self-Calibrating Qubit Readout

Group 12, QuaNaD Lab, PES University. Detect qubit-readout drift from the QEC syndrome stream, attribute it to readout or
physical noise, re-centre the linear discriminator boundary without labels, and measure the effect on the logical error rate
(LER). The baseline discriminator RTL targets an Arty A7-100T.

Paper: "Toward Self-Calibrating Qubit Readout: Syndrome-Guided Drift Adaptation on FPGAs", HiPC 2026 SRS (two pages).

## Status

Done: real IBM readout data (149 snapshots), drift generator fitted to it, LER damage under simulated and replayed real drift,
syndrome drift monitor, readout-vs-physical attribution, label-free boundary update, closed-loop LER comparison, RTL validation
of the baseline discriminator. RTL of the drift monitor (no DSP multipliers), of the label-free boundary re-centring and of an
Arty A7-100T top level with a UART link, each bit-exact with its model in RTL simulation, and a host program for
board-in-the-loop runs (`board_host.py`, see `BOARD.md`). The design built in Vivado 2025.2 for the xc7a100t meets timing at
100 MHz and has run on an Arty A7-100T: every board reply matched the bit-exact model, closed loop on simulated and replayed
real drift against frozen and periodic-recalibration baselines (`results/board_loop/README.md`).

Readout-vs-physical attribution is implemented in RTL (`rtl/attribution.v`): the rises in fire rate and round-to-round
correlation over 6 reference windows recorded at the start, scored by an integer logistic regression, bit-exact with its model.

Each block has also been placed and routed on its own for the RFSoC part xczu28dr-ffvg1517-2-e (`results/rfsoc_blocks/`).
The headline figures and table are built from the saved results: logical error rate over time (`results/ler_over_time/`),
the detector on the board and on the real data (`results/detector_figure/`), and resources, latency and closed-loop numbers
(`results/headline_table/`). `verify.py` regenerates them and `check_claims.py` recomputes every number of the paper
(see "Checking the results" below).

Not done: hardware syndromes (the board's decisions are applied to Stim-generated syndromes), twelve-week dataset (the data
cover 15.6 days), public release of the dataset, last-layer SGD in RTL (software model only).

## Main results

All from the Arty A7-100T unless marked; d = 5 rotated surface code, physical error 0.001, 1500 shots per window. Every
number here is checked by `check_claims.py`.

| Result | Value | Source |
|---|---|---|
| LER increase under a 1-sigma readout step, frozen boundary (3 seeds) | 18.9x (0.269% to 5.079%) | `results/board_loop/` |
| Recovery of that increase: detector-gated / always-on adaptation / periodic recalibration every 24 h | 96.5% / 96.4% / 86.6% (slow drift: 99.6% / 99.8% / 99.2%) | `results/board_loop/` |
| Step detected | in the first window after onset in 7 of 7 runs, from 250 QEC rounds | `results/board_loop/` |
| Convergence after the step | 1-2 updates of 1500 unlabelled points | `results/convergence_time/` |
| Where a frozen boundary hurts: frozen / oracle LER under the 1-sigma step, d = 5, simulation | 21.7x at p = 0.0005, 18.8x at 0.001, 7.5x at 0.0035, 5.0x at 0.005; threshold of this noise model about p = 0.007 | `results/noise_sweep/`, `results/threshold_check/` |
| Readout-vs-physical attribution AUC | 0.894 (1x readout error), 0.889 (2x); 1.000 / 0.989 without reset errors | `results/board_attribution/` |
| Re-centring logic | 1,091 LUT, 1.72% of the xc7a100t, in the placed and routed design; 0.26% of the RFSoC part | `results/headline_table/` |
| Classifier latency | 3 clocks (30 ns at 100 MHz), unchanged while the boundary updates: RTL simulation, and on the board with a separate test bitstream (12,582,912 points per run type, every point 3 clocks, including 343,332 / 328,290 that entered during an update) | `results/classifier_latency/`, `results/board_latency/` |
| Board against the bit-exact model | 31,515 closed-loop commands, 0 mismatches | `results/board_loop/` |

## Limitations

- The real data cover 149 snapshots over 15.6 days (ibm_fez, q0-q2), not twelve weeks, with a median spacing of 2.56 h (9 gaps
  over 6 h, longest 16 h). Individual cloud centroids move by up to 2.33 sigma (q1; q0 1.32, q2 0.91), but the shift of the
  decision-boundary midpoint stays within 0.46 sigma, so the effect on the LER is small: on replayed real drift the adaptive and
  frozen LER intervals overlap for q0 and q1, and on q0 periodic recalibration every 24 h gives a slightly lower LER than
  adaptation.
- Centroid jumps are larger at the steps where IBM's reported readout error changed on q0 and q2, but not on q1 (permutation
  tests within gap-length quartiles, p = 0.0088, 0.2419 and 0.0025; `results/real149/`). The board monitor's alarms on the real
  data show no link to those steps (`results/detector_figure/`). On q0 it alarms at most snapshots because its reference, the
  first snapshot, has an unusually low misassignment; `results/monitor_reference/` shows how the alarms change with a later
  reference (a check made after the board results were seen). An earlier Python monitor on 4000-shot windows
  (`results/real149/real_per_qubit_output.txt`) gives different alarm counts because its implementation and windows differ; the
  headline figure uses the board monitor.
- Reset errors cannot be told from readout errors in the syndromes; attribution is weaker at higher readout error (AUC 0.821 at
  3x in simulation).
- Per-ancilla asymmetry is not used in the RTL attribution (fire rate and round-to-round correlation only); adding it to those two
  features changes the AUC by less than 0.001 in the held-out protocol (`results/attribution_features/`).
- The frozen-boundary damage is largest relative to the oracle far below threshold (21.7x at p = 0.0005) and smaller near it
  (5.0x at p = 0.005, d = 5); in absolute LER the damage grows with p (4.3 to 8.4 points). The pre-registered 2-10x near
  threshold holds there; the far-below-threshold shrinkage does not hold for the ratio (`results/noise_sweep/`).
- The generator is phenomenological: rotation, gain and separation drift, correlated stochastic wander of the centroids and an
  optional T1-like decay, with parameters fitted to the IBM snapshots. It has no explicit resonator-frequency or Stark-shift
  parameters, and its drift check against the real centroids is in-sample (`results/generator_validation/`).
- Detector-gated and always-on adaptation give nearly the same LER.
- Syndromes are generated with Stim; the board classifies IQ points and adapts, but no syndromes come from real hardware.
- "No added latency" is measured on the board only with a separate test bitstream (`results/board_latency/`), which contains the classifier and the re-centring block wired as in `rtl/board_top.v` but not the drift monitor or the attribution block. The closed-loop design itself receives classify and update commands one after another over the serial port, so its runs do not overlap the two.
- The frozen test vectors (`rtl/frozen_vectors/`) are applied to the RTL in simulation. The board is checked against the same bit-exact models through its serial protocol (205 hardware-check commands and 31,515 closed-loop commands, 0 mismatches): the protocol cannot set the per-clock coefficients, resets or per-point step sizes that the stored vectors use, so the vector files themselves are not replayed on the board.
- Assumed, not measured: the downtime per labelled recalibration (swept in `results/periodic_downtime/`) and a 1 us QEC round.

## Layout

| Path | Contents |
|---|---|
| `data/` | 149 snapshots from ibm_fez, 11-27 Sep 2026: `iq_*.npz` (1000 kerneled IQ shots per state per qubit, q0-q2) and `metadata_*.json` (timestamp, backend, job id, measurement type, and per qubit T1, T2, readout error and readout length, plus the backend calibration time) |
| `collect_data.py`, `run_collection.bat` | IBM collection job (SamplerV2, kerneled readout) and the Windows scheduler wrapper |
| `selfcal_readout/` | IQ drift generator as an installable package (`pip install .`): base model, measured events, profiles refit to the IBM data, controlled drift. `iq_generator*.py` at the root are aliases of these modules, so older scripts run unchanged |
| `notebooks/validate_generator.ipynb` | Generator vs Lienhard et al. (t = 0), vs the 149 IBM snapshots, and its drift over time vs the real centroids |
| `analysis/` | `refit_generator.py` (fit generator drift to the 149 snapshots, 200-resample bootstrap), `validate_lienhard.py` (generator vs Lienhard et al. and the real data), outputs in `refit_results/` |
| `drift_framework.py` | Stim circuits with readout and physical noise; syndrome features (fire rate, round-to-round correlation, per-ancilla asymmetry) |
| `adaptive_boundary.py` | Shared `classify` and `misassign` |
| `adaptive_boundary_v5.py` | Current controller: fire-rate alarm and EM boundary update. `adaptive_boundary_v5.csv` holds the tuned step sizes that `ler_comparison.py` reads |
| `SPEC.md` | Exact detection statistic, update rule and safeguards |
| `rtl/` | Baseline discriminator (`discriminator.v`, Q1.15); drift monitor (`fire_rate_detector.v`, model `detector_model.py`); readout-vs-physical attribution (`attribution.v`, model `attribution_model.py`, detector layout `attr_layout.vh`); label-free boundary re-centring (`recentre.v`, model `recentre_model.py`, table `sigmoid_lut.mem`); board top level with UART (`board_top.v`, `uart.v`, pins `board_top.xdc`, protocol and model `board_model.py`); Vivado scripts `build.tcl`, `program.tcl` and `synth_blocks.tcl` (each block on its own); a testbench and a `validate_*.py` script for each block |
| `board_host.py`, `BOARD.md`, `board_results_report.py` | Host program for the board (find, check against the model, closed loop), the steps to build, program and run on the Arty A7-100T, and the summary of the board runs |
| `tests/` | Generator tests (`python -m pytest tests`) |
| `rtl/latency_engine.v`, `rtl/latency_test_top.v`, `rtl/build_latency.tcl`, `latency_host.py` | On-chip classifier latency test: a point on every clock into the classifier and the re-centring block while the boundary updates, input-to-result clocks counted on chip (separate bitstream; steps in `BOARD.md` section 7b). Settings and points table: `rtl/latency_cfg.vh`, `rtl/latency_points.mem` |
| `rtl/frozen_vectors/` | Frozen test vectors for the classifier and the re-centring block: stimulus files of the file-driven testbenches, the expected responses from the bit-exact models, and `SHA256SUMS` |
| `results/` | Outputs of the scripts below; each folder holds the summary the paper quotes |

Superseded scripts (adaptive_boundary v2-v4, early Gate 1 and attribution prototypes) were removed in b4d3b86 and remain in git
history.

## Paper results and where they come from

Run everything from the repo root.

| Paper result | Script | Results |
|---|---|---|
| Generator vs Lienhard et al. (t = 0), vs the real snapshots, and its drift over time | `generator_validation.py` (same checks as `notebooks/validate_generator.ipynb`) | `results/generator_validation/` |
| Frozen test vectors: checksums, models and (with `--rtl`, needs Icarus Verilog) RTL against the stored responses | `rtl/frozen_vectors.py [--rtl]` | `results/frozen_vectors/` |
| Threshold of the sweep's noise model: where the d = 5 and d = 7 curves cross | `threshold_check.py` | `results/threshold_check/` |
| Does per-ancilla asymmetry add to the attribution features of the RTL | `attribution_feature_check.py` (about 7 minutes) | `results/attribution_features/` |
| Real data: snapshot timing, per-qubit drift, detector on real events | `real_event_checks.py`, `real_per_qubit.py` (use `real_drift_detector.py`) | `results/real149/` |
| Generator fit (bootstrap, largest correlation 0.18) | `analysis/refit_generator.py` | `analysis/refit_results/` |
| LER damage under drift, d = 3 and 5 (Gate 1) | `qec_gate1_ler.py` | `results/gate1_149/` |
| Table I and closed-loop figure: frozen / periodic / oracle / adaptive LER | `ler_comparison.py`, then `closed_loop_report.py results/closed_loop` | `results/closed_loop/` |
| Informed decoder removes only part of the gap | `decoder_check.py` | `results/decoder_check/` |
| Gated variant vs update batch size | `ler_comparison.py --n-unl N`, then `summarise_gating.py results/gating` | `results/gating/` |
| Drift monitor: false alarms, detection of 0.25-0.35 sigma | `detector_scoring.py` | `results/detector_scoring/` |
| Attribution AUC 0.90; >= 0.997 vs gate/data/T1/dephasing; reset errors | `attribution_heldout.py` | `results/attribution_heldout/` |
| RTL vs bit-exact model, 0 mismatches | `rtl/validate_discriminator.py` (needs Icarus Verilog) | `results/rtl_validation/` |
| Drift monitor RTL vs bit-exact model (not in the HiPC paper) | `rtl/validate_detector.py` (needs Icarus Verilog) | `results/detector_rtl_v1_validation/` (current RTL, no DSP multipliers); `results/detector_rtl_validation/` (earlier v0) |
| Re-centring RTL vs bit-exact model, incl. all 149 snapshots (not in the HiPC paper) | `rtl/validate_recentre_rtl.py` (needs Icarus Verilog) | `results/recentre_rtl_validation/` |
| Whole board design through its serial pins vs model, incl. a closed loop (not in the HiPC paper) | `rtl/validate_board.py` (needs Icarus Verilog) | `results/board_rtl_validation/` |
| Calibrated integer attribution vs the float classifier: AUC on held-out drift kinds at five readout-error levels, and the closed loop (not in the HiPC paper) | `rtl/validate_attribution_model.py` | `results/attribution_fixed_point/` |
| Attribution RTL vs bit-exact model (not in the HiPC paper) | `rtl/validate_attribution_rtl.py` (needs Icarus Verilog) | `results/attribution_rtl_validation/` |
| Vivado build of the board design: timing and resources, also per block out of context (not in the HiPC paper) | `rtl/build.tcl`, `rtl/synth_blocks.tcl` (Vivado) | `results/board_vivado/` |
| Each block on its own on the RFSoC part xczu28dr-ffvg1517-2-e: resources and timing, out of context at 100 MHz (not in the HiPC paper) | `rtl/synth_blocks.tcl -tclargs xczu28dr-ffvg1517-2-e` (Vivado, Enterprise licence) | `results/rfsoc_blocks/` |
| Periodic labelled recalibration with downtime (intervals 4-96 h, downtime per recalibration swept) vs label-free adaptation (not in the HiPC paper) | `periodic_downtime.py --seeds 8 --out-dir results/periodic_downtime` | `results/periodic_downtime/` |
| Convergence time after a step drift: updates to 90% / 95% recovery, board (3 seeds) and simulation (8 seeds) (not in the HiPC paper) | `convergence_time.py` | `results/convergence_time/` |
| Arty A7-100T: every reply vs the model (not in the HiPC paper) | `board_host.py check` (board) | `results/board_check/` |
| Arty A7-100T closed loop: LER, recovery, detection latency, update time (not in the HiPC paper) | `board_host.py loop` (board), then `board_results_report.py` | `results/board_loop/` |
| Arty A7-100T readout-vs-physical attribution at two readout-error levels (not in the HiPC paper) | `board_host.py attribution` (board) | `results/board_attribution/` |
| Fixed-point boundary update vs float EM step (not in the HiPC paper) | `rtl/validate_recentre.py` | `results/recentre_model_check/` |
| Attribution ROC figure (single column) | `attribution_heldout.py --roc-points`, then `roc_figure.py results/attribution_heldout` | `results/attribution_heldout/roc_figure_w250.pdf` |
| Label-free per-sample SGD vs batch EM (mechanism b, software model, misassignment only) | `sgd_boundary.py` | `results/sgd_boundary/` |
| Noise-regime sweep, d = 3 and 5, p = 0.0005-0.005 (not in the HiPC paper) | `ler_comparison.py --d D --pphys P`, then `noise_sweep_report.py results/noise_sweep` | `results/noise_sweep/` |
| Headline figure 1: LER over wall-clock time, frozen / periodic / adaptive, simulated and replayed real drift, from the board runs | `headline_ler_figure.py` | `results/ler_over_time/` |
| Headline figure 2: attribution ROC on the board, and the board's alarms on the real data against events and IBM calibration changes | `headline_detector_figure.py` | `results/detector_figure/` |
| Headline table: resources and latency per block (Artix-7 and RFSoC), closed-loop numbers | `headline_table.py` | `results/headline_table/` |
| Classifier latency while the boundary is re-centred (RTL simulation) | `rtl/validate_classifier_latency.py` (needs Icarus Verilog) | `results/classifier_latency/` |
| Classifier latency on the board while the boundary updates: 3 clocks for every point, control with one extra register reported as 4 clocks, bitstream, timing and resources of the test design | `latency_host.py` (board, steps in `BOARD.md` section 7b) | `results/board_latency/` |
| On-chip classifier latency test in simulation: clean runs, control, three planted faults, serial-port top level | `rtl/validate_latency_test.py` (needs Icarus Verilog) | `results/latency_test/` |
| Smaller re-centring block identical, clock for clock, to the one in the earlier board runs | `rtl/validate_recentre_equivalence.py` (needs git and Icarus Verilog) | `results/recentre_equivalence/` |
| Monitor alarms on the real data with a different healthy reference (bit-exact model, sensitivity check) | `monitor_reference_check.py` | `results/monitor_reference/` |
| Every number of the paper, recomputed from the raw files | `check_claims.py` | `results/claims/claims.md` |

## Checking the results

```
python verify.py
```
regenerates every figure, table and summary that is built from saved results (about 1 minute) in a temporary copy, checks that
the text outputs are identical to the repository, and runs `check_claims.py`. `python verify.py --rtl` also reruns the RTL
simulations (about 45 minutes, needs Icarus Verilog). The last full `--rtl` pass was on 6 December 2026; the RTL files have not changed since (the frozen-vectors RTL check was run again after that). The long simulations, the board runs and the Vivado builds are not rerun
(nor `threshold_check.py` and `attribution_feature_check.py`, whose Stim samples differ between computers); the folders above
name their commands.

Gate 1 and Gate 2 are the project's two milestones: the drift study (file names with `gate1`) and the adaptation work (`gate2`). Earlier Gate 2 runs are in `results/gate2/`; `results/regression/` holds consistency checks of `ler_comparison.py`.

### Commands behind `results/closed_loop/` (from each folder's `run_config.json`)

```
python ler_comparison.py --scenarios step_q1 slow_q1 --seeds 8 --no-detector --out-dir results/closed_loop/controlled
python ler_comparison.py --scenarios refit_q0 refit_q1 refit_q2 --seeds 8 --no-detector --out-dir results/closed_loop/fitted
python ler_comparison.py --scenarios real_q0 real_q1 real_q2 --seeds 8 --no-detector --out-dir results/closed_loop/real
python ler_comparison.py --scenarios physical_quiet_q1 step_physical_q1 --seeds 8 --no-detector --out-dir results/closed_loop/combined
python closed_loop_report.py results/closed_loop
```

The noise sweep uses the same script with `--scenarios step_q1 slow_q1 --seeds 8 --no-detector --d D --pphys P --out-dir results/noise_sweep/dD_pP`
for D in 3, 5 and P in 0.0005, 0.001, 0.002, 0.0035, 0.005 (each folder's `run_config.json` holds the exact command).

These runs take a long time; `ler_comparison.py` refuses to overwrite an existing output folder unless given `--force`.

## Requirements

Python 3 with numpy, scipy, matplotlib, scikit-learn, stim and pymatching (the generator package alone needs only numpy). The notebook needs Jupyter. Data collection also needs qiskit and
qiskit-ibm-runtime with an IBM Quantum account. RTL validation needs Icarus Verilog (`iverilog`, `vvp`) on PATH. The board needs Vivado and pyserial (`BOARD.md`).

## Branches

`gate2-adaptation` is the current branch. `main` holds the automatic data-collection commits (its `data/` is identical to
this branch's); `iq-generator`, `qec-detector` and `discriminator-baseline` hold the earlier stream work.
