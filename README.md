# Self-Calibrating Qubit Readout

Group 12, QuaNaD Lab, PES University. Detect qubit-readout drift from the QEC syndrome stream, attribute it to readout or
physical noise, re-centre the linear discriminator boundary without labels, and measure the effect on the logical error rate
(LER). The baseline discriminator RTL targets an Arty A7-100T.

Paper: "Toward Self-Calibrating Qubit Readout: Syndrome-Guided Drift Adaptation on FPGAs", HiPC 2026 SRS (two pages).

## Status

Done: real IBM readout data (149 snapshots), drift generator fitted to it, LER damage under simulated and replayed real drift,
syndrome drift monitor, readout-vs-physical attribution, label-free boundary update, closed-loop LER comparison, RTL validation
of the baseline discriminator.

Not done: monitor and adaptation in RTL, their resource cost, hardware syndromes, board-in-the-loop closed loop, twelve-week
dataset. All QEC results are Stim simulations; the monitor and adaptation are software models.

## Layout

| Path | Contents |
|---|---|
| `data/` | 149 snapshots from ibm_fez, 11-27 Sep 2026: `iq_*.npz` (1000 kerneled IQ shots per state per qubit, q0-q2) and `metadata_*.json` (timestamp, backend, job id, measurement type, and per qubit T1, T2, readout error and readout length, plus the backend calibration time) |
| `collect_data.py`, `run_collection.bat` | IBM collection job (SamplerV2, kerneled readout) and the Windows scheduler wrapper |
| `iq_generator*.py` | IQ drift generator: base model, controlled drift, measured events, profiles refit to the IBM data |
| `analysis/` | `refit_generator.py` (fit generator drift to the 149 snapshots, 200-resample bootstrap), `validate_lienhard.py` (generator vs Lienhard et al. and the real data), outputs in `refit_results/` |
| `drift_framework.py` | Stim circuits with readout and physical noise; syndrome features (fire rate, round-to-round correlation, per-ancilla asymmetry) |
| `adaptive_boundary.py` | Shared `classify` and `misassign` |
| `adaptive_boundary_v5.py` | Current controller: fire-rate alarm and EM boundary update. `adaptive_boundary_v5.csv` holds the tuned step sizes that `ler_comparison.py` reads |
| `SPEC.md` | Exact detection statistic, update rule and safeguards |
| `rtl/` | Baseline discriminator (`discriminator.v`, Q1.15), constraints, testbenches, bit-exact Python model, validation script |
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

Earlier Gate 2 runs are in `results/gate2/`; `results/regression/` holds consistency checks of `ler_comparison.py`.

### Commands behind `results/closed_loop/` (from each folder's `run_config.json`)

```
python ler_comparison.py --scenarios step_q1 slow_q1 --seeds 8 --no-detector --out-dir results/closed_loop/controlled
python ler_comparison.py --scenarios refit_q0 refit_q1 refit_q2 --seeds 8 --no-detector --out-dir results/closed_loop/fitted
python ler_comparison.py --scenarios real_q0 real_q1 real_q2 --seeds 8 --no-detector --out-dir results/closed_loop/real
python ler_comparison.py --scenarios physical_quiet_q1 step_physical_q1 --seeds 8 --no-detector --out-dir results/closed_loop/combined
python closed_loop_report.py results/closed_loop
```

These runs take a long time; `ler_comparison.py` refuses to overwrite an existing output folder unless given `--force`.

## Requirements

Python 3 with numpy, scipy, matplotlib, scikit-learn, stim and pymatching. Data collection also needs qiskit and
qiskit-ibm-runtime with an IBM Quantum account. RTL validation needs Icarus Verilog (`iverilog`, `vvp`) on PATH.

## Branches

`gate2-adaptation` is the current branch. `main` holds the automatic data-collection commits (its `data/` is identical to
this branch's); `iq-generator`, `qec-detector` and `discriminator-baseline` hold the earlier stream work.
