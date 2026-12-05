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
| 9 | Data | Snapshot spacing | median 2.56 h, max 16.00 h, 9 gaps over 6 h | median 2.56 h, max 16.00 h, 9 gaps over 6 h | pass |
| 10 | Data (E1) | Largest centroid shift from snapshot 0 (cloud sigma), q0 / q1 / q2 | 1.32 / 2.33 / 0.91 | 1.32 / 2.33 / 0.91 | pass |
| 11 | Data (E1) | Snapshots with centroid shift above 1 sigma, q0 / q1 / q2 | 108 / 9 / 0 | 108 / 9 / 0 | pass |
| 12 | Data (E1) | Largest boundary-midpoint shift along the centroid axis (sigma), q0 / q1 / q2 | 0.34 / 0.46 / 0.46 | 0.34 / 0.46 / 0.46 | pass |
| 13 | Data (E1) | Centroid jumps at IBM readout_error changes vs elsewhere, permutation test within gap quartiles, p for q0 / q1 / q2 | 0.0088 / 0.2419 / 0.0025 | 0.0088 / 0.2419 / 0.0025 | pass |
| 14 | Noise sweep (E2) | Step, d = 5, simulation: frozen / oracle at p = 0.0005 / 0.001 / 0.0035 / 0.005 | 21.7 / 18.8 / 7.5 / 5.0 | 21.7 / 18.8 / 7.5 / 5.0 | pass |
| 15 | Noise sweep (E2) | Step, d = 3, simulation: frozen / oracle at p = 0.0035 / 0.005 | 4.0 / 3.4 | 4.0 / 3.4 | pass |
| 16 | Noise sweep (E2) | Step, d = 5: frozen minus oracle LER (points) at p = 0.0005 / 0.005 | 4.3 / 8.4 | 4.3 / 8.4 | pass |
| 17 | Noise sweep (E2) | Threshold of the sweep's noise model: d = 5 and d = 7 curves cross at p | 0.007 | 0.007 | pass |
| 18 | Board | Software LER inside the board's 95% interval (same Stim outcomes), rows of the board-loop table | 56 of 56 rows, largest difference 0.036 points | 56 of 56 rows, largest difference 0.036 points | pass |
| 19 | Frozen vectors | Classifier: cycles, model mismatches; re-centring: points, updates, model mismatches | 9,780 cycles, 0; 8,014 points, 97 updates, 0 | 9,780 cycles, 0; 8,014 points, 97 updates, 0 | pass |
| 20 | Frozen vectors | RTL simulation on the stored stimulus: classifier / re-centring mismatches | 0 / 0 | 0 / 0 | pass |
| 21 | Attribution | Held-out AUC, all three features vs the RTL's pair (fire rate + correlation): all kinds pooled / without reset errors | 0.898 vs 0.898 / 1.000 vs 1.000 | 0.898 vs 0.898 / 1.000 vs 1.000 | pass |
| 22 | Attribution | Largest AUC difference between all three features and the RTL's pair | below 0.001 | below 0.001 | pass |
| 23 | Artix-7 | Board design timing (WNS / WHS) | 0.964 / 0.013 ns | 0.964 / 0.013 ns | pass |
| 24 | Artix-7 | Board design totals | 5,612 LUT, 5,015 FF, 4 DSP, 1 BRAM | 5,612 LUT, 5,015 FF, 4 DSP, 1 BRAM | pass |
| 25 | Artix-7 | Re-centring in the design | 1,091 (1.72%) | 1,091 (1.72%) | pass |
| 26 | Artix-7 | Drift monitor in the design | 1,118 (1.76%) | 1,118 (1.76%) | pass |
| 27 | Artix-7 | Attribution in the design | 2,389 (3.77%) | 2,389 (3.77%) | pass |
| 28 | Artix-7 | Classifier in the design (LUT) | 51 | 51 | pass |
| 29 | Artix-7 | Classifier + re-centring per readout channel in the design | 1,142 (1.80%) | 1,142 (1.80%) | pass |
| 30 | Artix-7 OOC | Classifier LUT / DSP / Fmax / latency | 21 / 2 / 181.1 MHz / 3 clocks | 21 / 2 / 181.1 MHz / 3 clocks | pass |
| 31 | Artix-7 OOC | Re-centring LUT / FF / DSP / BRAM / Fmax | 1,084 (1.71%) / 1021 / 2 / 0.5 / 116.8 MHz | 1,084 (1.71%) / 1021 / 2 / 0.5 / 116.8 MHz | pass |
| 32 | Artix-7 OOC | Drift monitor LUT / Fmax | 1053 / 151.8 MHz | 1053 / 151.8 MHz | pass |
| 33 | Artix-7 OOC | Attribution LUT / Fmax | 2383 / 123.5 MHz | 2383 / 123.5 MHz | pass |
| 34 | Artix-7 OOC | Fmax = 1000 / (10 - WNS), all four blocks | consistent | consistent | pass |
| 35 | RFSoC OOC | Classifier LUT / Fmax | 20 / 482.2 MHz | 20 / 482.2 MHz | pass |
| 36 | RFSoC OOC | Drift monitor LUT / Fmax | 1,030 (0.24%) / 303.4 MHz | 1,030 (0.24%) / 303.4 MHz | pass |
| 37 | RFSoC OOC | Re-centring LUT / Fmax | 1,093 (0.26%) / 258.1 MHz | 1,093 (0.26%) / 258.1 MHz | pass |
| 38 | RFSoC OOC | Attribution LUT / Fmax | 2,409 (0.57%) / 259.6 MHz | 2,409 (0.57%) / 259.6 MHz | pass |
| 39 | RFSoC OOC | All four blocks meet timing at 100 MHz | yes | yes | pass |
| 40 | RTL | Re-centring equivalence with the earlier block: random / worst case clocks, mismatches | 3,000,000 / 28,855,418 clocks, 0 mismatches | 3,000,000 / 28,855,418 clocks, 0 mismatches | pass |
| 41 | RTL | One-bit-narrower versions caught | 3 of 3 | 3 of 3 | pass |
| 42 | RTL | Re-centring RTL against the model | 1,801,622 points, 0 mismatches | 1,801,622 points, 0 mismatches | pass |
| 43 | RTL | Whole design through the serial pins: tests, wrong replies | 7 tests, 0 wrong | 7 tests, 0 wrong | pass |
| 44 | RTL | Classifier latency during updates: late clocks | 0 | 0 | pass |
| 45 | RTL | Points classified during updates | 10,644 | 10,644 | pass |
| 46 | RTL | Re-centring update time on the board | 446-480 clocks (4.5-4.8 us) | 446-480 clocks (4.5-4.8 us) | pass |
| 47 | Board | Closed-loop runs against the bit-exact model | 31,515 commands, 0 mismatches | 31,515 commands, 0 mismatches | pass |
| 48 | Board | Hardware check: commands, wrong replies | 205, 0 | 205, 0 | pass |
| 49 | Board | Final-bitstream repeats of step_q1 and slow_q1 | identical | identical | pass |
| 50 | LER | Healthy LER (quiet_q1 frozen, 3 seeds) | 0.269% | 0.269% | pass |
| 51 | LER | Frozen LER under the 1-sigma step (3 seeds) | 5.079% | 5.079% | pass |
| 52 | LER | LER increase under the step | 18.9x | 18.9x | pass |
| 53 | LER | Recovery, step: gated | 96.5% | 96.5% | pass |
| 54 | LER | Recovery, step: always fast | 96.4% | 96.4% | pass |
| 55 | LER | Recovery, step: periodic 24 h | 86.6% | 86.6% | pass |
| 56 | LER | Recovery, step: lowest single seed (gated) | 95.7% | 95.7% | pass |
| 57 | LER | Recovery, slow: gated | 99.6% | 99.6% | pass |
| 58 | LER | Recovery, slow: always fast | 99.8% | 99.8% | pass |
| 59 | LER | Recovery, slow: periodic 24 h | 99.2% | 99.2% | pass |
| 60 | LER | Real q0 frozen / gated (board) | 0.493% / 0.451% | 0.493% / 0.451% | pass |
| 61 | LER | Real q1 frozen / gated (board) | 0.875% / 0.814% | 0.875% / 0.814% | pass |
| 62 | LER | Real q2 frozen / gated (board) | 0.035% / 0.034% | 0.035% / 0.034% | pass |
| 63 | LER | Real q0, q1: 95% intervals of frozen and gated | overlap, overlap | overlap, overlap | pass |
| 64 | LER | Real q0: periodic 24 h vs gated (board) | 0.436% vs 0.451% | 0.436% vs 0.451% | pass |
| 65 | LER | Physical drift only: frozen LER (seed 200) healthy vs physical ramp | 0.295% vs 0.549% | 0.295% vs 0.549% | pass |
| 66 | LER | Physical drift only: gated vs frozen | 0.541% vs 0.549% | 0.541% vs 0.549% | pass |
| 67 | Detection | Step detected in the first window after onset, no earlier alarm | 7 of 7 runs; windows 1500, 250, 50 shots | 7 of 7 runs; windows 1500, 250, 50 shots | pass |
| 68 | Convergence | Board: updates to 90% recovery (3 seeds, fast and gated) | 1-2 updates | 1-2 updates | pass |
| 69 | Convergence | Board: updates to 95% recovery | 1-2 updates | 1-2 updates | pass |
| 70 | Convergence | Simulation: updates to 90% recovery (8 seeds) | 1-2 updates | 1-2 updates | pass |
| 71 | Convergence | Simulation, gated: updates to 95% recovery | 1-3 updates | 1-3 updates | pass |
| 72 | Convergence | Board: recovery after one update | 73-103% | 73-103% | pass |
| 73 | Downtime | step_q1: gated / periodic 12 h LER | 0.437% / 0.431% | 0.437% / 0.431% | pass |
| 74 | Downtime | step_q1: periodic 12 h downtime at 10 min / 60 min | 1.36% / 8.14% | 1.36% / 8.14% | pass |
| 75 | Downtime | step_q1: periodic 24 h LER | 0.951% | 0.951% | pass |
| 76 | Downtime | slow_q1: gated / periodic 24 h LER | 0.282% / 0.279% | 0.282% / 0.279% | pass |
| 77 | Downtime | slow_q1: periodic 24 h downtime at 10 min / 60 min | 0.68% / 4.07% | 0.68% / 4.07% | pass |
| 78 | Downtime | real_q1: gated / periodic 4 h / periodic 24 h / frozen LER | 0.836% / 0.759% / 0.963% / 0.892% | 0.836% / 0.759% / 0.963% / 0.892% | pass |
| 79 | Downtime | real_q1: periodic 4 h downtime at 10 min / 60 min | 2.60% / 15.62% | 2.60% / 15.62% | pass |
| 80 | Attribution | Simulation AUC at 0.5x / 1x / 1.5x / 2x / 3x readout error (integer = float) | 0.890 / 0.894 / 0.901 / 0.888 / 0.821 | 0.890 / 0.894 / 0.901 / 0.888 / 0.821 | pass |
| 81 | Attribution | Board AUC at 1x / 2x | 0.894 / 0.889 | 0.894 / 0.889 | pass |
| 82 | Attribution | Board AUC without reset errors at 1x / 2x | 1.000 / 0.989 | 1.000 / 0.989 | pass |
| 83 | Attribution | Board decision = float decision | 1080/1080 | 1080/1080 | pass |
| 84 | Attribution | Board attribution test: commands, mismatches | 2182, 0 | 2182, 0 | pass |
| 85 | Attribution | Decay drift called readout at 2x | 44/60 | 44/60 | pass |
| 86 | Attribution | Reset errors called readout at 1x and 2x | 60/60, 60/60 | 60/60, 60/60 | pass |
| 87 | Attribution | Closed loop step_q1: alarmed windows called readout (frozen, gated) | 29/29, 2/2 | 29/29, 2/2 | pass |
| 88 | Attribution | Closed loop physical_quiet_q1: alarmed called readout (frozen, gated) | 0/2, 0/2 | 0/2, 0/2 | pass |
| 89 | Attribution | Closed loop real q0 / q1 / q2, frozen: alarmed called readout | 133/133, 15/15, 23/23 | 133/133, 15/15, 23/23 | pass |
| 90 | Real alarms | Board alarms at IBM readout_error changes vs elsewhere, q0 | 89% vs 90% | 89% vs 90% | pass |
| 91 | Real alarms | Same, q1 | 6% vs 12% | 6% vs 12% | pass |
| 92 | Real alarms | Same, q2 | 15% vs 16% | 15% vs 16% | pass |
| 93 | Real alarms | q1: event snapshots alarmed / scored snapshots without event alarmed | 15/17, 0/121 | 15/17, 0/121 | pass |
| 94 | Real alarms | q0: alarms on the board, all snapshots | 133/149 | 133/149 | pass |
| 95 | Monitor reference | q0, reference snapshots 1-6 (model): alarms / false alarms | 3 / 142, 0 / 139 | 3 / 142, 0 / 139 | pass |
| 96 | Monitor reference | q1, reference snapshots 1-6 (model): events alarmed | 11 / 17 | 11 / 17 | pass |

96 of 96 claims pass.
