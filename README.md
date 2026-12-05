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

Not done: RFSoC synthesis, hardware syndromes (the board's decisions are applied to Stim-generated syndromes), twelve-week
dataset.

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
| `results/` | Outputs of the scripts below; each folder holds the summary the paper quotes |

Superseded scripts (adaptive_boundary v2-v4, early Gate 1 and attribution prototypes) were removed in b4d3b86 and remain in git
history.

## Paper results and where they come from

Run everything from the repo root.

| Paper result | Script | Results |
|---|---|---|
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

Earlier Gate 2 runs are in `results/gate2/`; `results/regression/` holds consistency checks of `ler_comparison.py`.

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
