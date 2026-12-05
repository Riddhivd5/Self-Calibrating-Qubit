# Claims check

Every number below is recomputed from the raw result files by `check_claims.py`.

| # | area | claim | paper value | recomputed | result |
|---|---|---|---|---|---|
| 1 | Data | Real IBM data (ibm_fez, q0-q2) | 149 snapshots over 15.6 days | 149 snapshots over 15.6 days | pass |
| 2 | Generator | Generator at t = 0: R / Gaussian fidelity | 21.9 / 0.990 | 21.9 / 0.990 | pass |
| 3 | Generator | Lienhard et al. well-separated qubits: R range; generator inside | 20.0-33.6, inside | 20.0-33.6, inside | pass |
| 4 | Generator | Profile R vs real median R, q0 / q1 / q2 | 18.1 vs 18.5 / 17.1 vs 18.9 / 36.9 vs 37.5 | 18.1 vs 18.5 / 17.1 vs 18.9 / 36.9 vs 37.5 | pass |
| 5 | Generator | Assignment error, generator vs real median, q0 / q1 / q2 | 1.67% vs 2.00% / 1.93% vs 1.80% / 0.11% vs 0.45% | 1.67% vs 2.00% / 1.93% vs 1.80% / 0.11% vs 0.45% | pass |
| 6 | Generator | Drift, median abs midpoint shift (sigma), generator vs real, q0 / q1 / q2 | 0.06 vs 0.24 / 0.14 vs 0.05 / 0.09 vs 0.10 | 0.06 vs 0.24 / 0.14 vs 0.05 / 0.09 vs 0.10 | pass |
| 7 | Generator | Drift, max abs shift (sigma), generator vs real, q1 | 0.84 vs 0.46 | 0.84 vs 0.46 | pass |
| 8 | Generator | Drift, mean shift (sigma), q0 real vs generator | +0.23 vs -0.05 | +0.23 vs -0.05 | pass |
| 9 | Artix-7 | Board design timing (WNS / WHS) | 0.964 / 0.013 ns | 0.964 / 0.013 ns | pass |
| 10 | Artix-7 | Board design totals | 5,612 LUT, 5,015 FF, 4 DSP, 1 BRAM | 5,612 LUT, 5,015 FF, 4 DSP, 1 BRAM | pass |
| 11 | Artix-7 | Re-centring in the design | 1,091 (1.72%) | 1,091 (1.72%) | pass |
| 12 | Artix-7 | Drift monitor in the design | 1,118 (1.76%) | 1,118 (1.76%) | pass |
| 13 | Artix-7 | Attribution in the design | 2,389 (3.77%) | 2,389 (3.77%) | pass |
| 14 | Artix-7 | Classifier in the design (LUT) | 51 | 51 | pass |
| 15 | Artix-7 OOC | Classifier LUT / DSP / Fmax / latency | 21 / 2 / 181.1 MHz / 3 clocks | 21 / 2 / 181.1 MHz / 3 clocks | pass |
| 16 | Artix-7 OOC | Re-centring LUT / FF / DSP / BRAM / Fmax | 1,084 (1.71%) / 1021 / 2 / 0.5 / 116.8 MHz | 1,084 (1.71%) / 1021 / 2 / 0.5 / 116.8 MHz | pass |
| 17 | Artix-7 OOC | Drift monitor LUT / Fmax | 1053 / 151.8 MHz | 1053 / 151.8 MHz | pass |
| 18 | Artix-7 OOC | Attribution LUT / Fmax | 2383 / 123.5 MHz | 2383 / 123.5 MHz | pass |
| 19 | Artix-7 OOC | Fmax = 1000 / (10 - WNS), all four blocks | consistent | consistent | pass |
| 20 | RFSoC OOC | Classifier LUT / Fmax | 20 / 482.2 MHz | 20 / 482.2 MHz | pass |
| 21 | RFSoC OOC | Drift monitor LUT / Fmax | 1,030 (0.24%) / 303.4 MHz | 1,030 (0.24%) / 303.4 MHz | pass |
| 22 | RFSoC OOC | Re-centring LUT / Fmax | 1,093 (0.26%) / 258.1 MHz | 1,093 (0.26%) / 258.1 MHz | pass |
| 23 | RFSoC OOC | Attribution LUT / Fmax | 2,409 (0.57%) / 259.6 MHz | 2,409 (0.57%) / 259.6 MHz | pass |
| 24 | RFSoC OOC | All four blocks meet timing at 100 MHz | yes | yes | pass |
| 25 | RTL | Re-centring equivalence with the earlier block: random / worst case clocks, mismatches | 3,000,000 / 28,855,418 clocks, 0 mismatches | 3,000,000 / 28,855,418 clocks, 0 mismatches | pass |
| 26 | RTL | One-bit-narrower versions caught | 3 of 3 | 3 of 3 | pass |
| 27 | RTL | Re-centring RTL against the model | 1,801,622 points, 0 mismatches | 1,801,622 points, 0 mismatches | pass |
| 28 | RTL | Whole design through the serial pins: tests, wrong replies | 7 tests, 0 wrong | 7 tests, 0 wrong | pass |
| 29 | RTL | Classifier latency during updates: late clocks | 0 | 0 | pass |
| 30 | RTL | Points classified during updates | 10,644 | 10,644 | pass |
| 31 | RTL | Re-centring update time on the board | 446-480 clocks (4.5-4.8 us) | 446-480 clocks (4.5-4.8 us) | pass |
| 32 | Board | Closed-loop runs against the bit-exact model | 31,515 commands, 0 mismatches | 31,515 commands, 0 mismatches | pass |
| 33 | Board | Hardware check: commands, wrong replies | 205, 0 | 205, 0 | pass |
| 34 | Board | Final-bitstream repeats of step_q1 and slow_q1 | identical | identical | pass |
| 35 | LER | Healthy LER (quiet_q1 frozen, 3 seeds) | 0.269% | 0.269% | pass |
| 36 | LER | Frozen LER under the 1-sigma step (3 seeds) | 5.079% | 5.079% | pass |
| 37 | LER | LER increase under the step | 18.9x | 18.9x | pass |
| 38 | LER | Recovery, step: gated | 96.5% | 96.5% | pass |
| 39 | LER | Recovery, step: always fast | 96.4% | 96.4% | pass |
| 40 | LER | Recovery, step: periodic 24 h | 86.6% | 86.6% | pass |
| 41 | LER | Recovery, step: lowest single seed (gated) | 95.7% | 95.7% | pass |
| 42 | LER | Recovery, slow: gated | 99.6% | 99.6% | pass |
| 43 | LER | Recovery, slow: always fast | 99.8% | 99.8% | pass |
| 44 | LER | Recovery, slow: periodic 24 h | 99.2% | 99.2% | pass |
| 45 | LER | Real q0 frozen / gated (board) | 0.493% / 0.451% | 0.493% / 0.451% | pass |
| 46 | LER | Real q1 frozen / gated (board) | 0.875% / 0.814% | 0.875% / 0.814% | pass |
| 47 | LER | Real q2 frozen / gated (board) | 0.035% / 0.034% | 0.035% / 0.034% | pass |
| 48 | LER | Real q0, q1: 95% intervals of frozen and gated | overlap, overlap | overlap, overlap | pass |
| 49 | LER | Real q0: periodic 24 h vs gated (board) | 0.436% vs 0.451% | 0.436% vs 0.451% | pass |
| 50 | LER | Physical drift only: frozen LER (seed 200) healthy vs physical ramp | 0.295% vs 0.549% | 0.295% vs 0.549% | pass |
| 51 | LER | Physical drift only: gated vs frozen | 0.541% vs 0.549% | 0.541% vs 0.549% | pass |
| 52 | Detection | Step detected in the first window after onset, no earlier alarm | 7 of 7 runs; windows 1500, 250, 50 shots | 7 of 7 runs; windows 1500, 250, 50 shots | pass |
| 53 | Convergence | Board: updates to 90% recovery (3 seeds, fast and gated) | 1-2 updates | 1-2 updates | pass |
| 54 | Convergence | Board: updates to 95% recovery | 1-2 updates | 1-2 updates | pass |
| 55 | Convergence | Simulation: updates to 90% recovery (8 seeds) | 1-2 updates | 1-2 updates | pass |
| 56 | Convergence | Simulation, gated: updates to 95% recovery | 1-3 updates | 1-3 updates | pass |
| 57 | Convergence | Board: recovery after one update | 73-103% | 73-103% | pass |
| 58 | Downtime | step_q1: gated / periodic 12 h LER | 0.437% / 0.431% | 0.437% / 0.431% | pass |
| 59 | Downtime | step_q1: periodic 12 h downtime at 10 min / 60 min | 1.36% / 8.14% | 1.36% / 8.14% | pass |
| 60 | Downtime | step_q1: periodic 24 h LER | 0.951% | 0.951% | pass |
| 61 | Downtime | slow_q1: gated / periodic 24 h LER | 0.282% / 0.279% | 0.282% / 0.279% | pass |
| 62 | Downtime | slow_q1: periodic 24 h downtime at 10 min / 60 min | 0.68% / 4.07% | 0.68% / 4.07% | pass |
| 63 | Downtime | real_q1: gated / periodic 4 h / periodic 24 h / frozen LER | 0.836% / 0.759% / 0.963% / 0.892% | 0.836% / 0.759% / 0.963% / 0.892% | pass |
| 64 | Downtime | real_q1: periodic 4 h downtime at 10 min / 60 min | 2.60% / 15.62% | 2.60% / 15.62% | pass |
| 65 | Attribution | Simulation AUC at 0.5x / 1x / 1.5x / 2x / 3x readout error (integer = float) | 0.890 / 0.894 / 0.901 / 0.888 / 0.821 | 0.890 / 0.894 / 0.901 / 0.888 / 0.821 | pass |
| 66 | Attribution | Board AUC at 1x / 2x | 0.894 / 0.889 | 0.894 / 0.889 | pass |
| 67 | Attribution | Board AUC without reset errors at 1x / 2x | 1.000 / 0.989 | 1.000 / 0.989 | pass |
| 68 | Attribution | Board decision = float decision | 1080/1080 | 1080/1080 | pass |
| 69 | Attribution | Board attribution test: commands, mismatches | 2182, 0 | 2182, 0 | pass |
| 70 | Attribution | Decay drift called readout at 2x | 44/60 | 44/60 | pass |
| 71 | Attribution | Reset errors called readout at 1x and 2x | 60/60, 60/60 | 60/60, 60/60 | pass |
| 72 | Attribution | Closed loop step_q1: alarmed windows called readout (frozen, gated) | 29/29, 2/2 | 29/29, 2/2 | pass |
| 73 | Attribution | Closed loop physical_quiet_q1: alarmed called readout (frozen, gated) | 0/2, 0/2 | 0/2, 0/2 | pass |
| 74 | Attribution | Closed loop real q0 / q1 / q2, frozen: alarmed called readout | 133/133, 15/15, 23/23 | 133/133, 15/15, 23/23 | pass |
| 75 | Real alarms | Board alarms at IBM readout_error changes vs elsewhere, q0 | 89% vs 90% | 89% vs 90% | pass |
| 76 | Real alarms | Same, q1 | 6% vs 12% | 6% vs 12% | pass |
| 77 | Real alarms | Same, q2 | 15% vs 16% | 15% vs 16% | pass |
| 78 | Real alarms | q1: event snapshots alarmed / scored snapshots without event alarmed | 15/17, 0/121 | 15/17, 0/121 | pass |
| 79 | Real alarms | q0: alarms on the board, all snapshots | 133/149 | 133/149 | pass |
| 80 | Monitor reference | q0, reference snapshots 1-6 (model): alarms / false alarms | 3 / 142, 0 / 139 | 3 / 142, 0 / 139 | pass |
| 81 | Monitor reference | q1, reference snapshots 1-6 (model): events alarmed | 11 / 17 | 11 / 17 | pass |

81 of 81 claims pass.
