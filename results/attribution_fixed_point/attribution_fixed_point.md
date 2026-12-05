# Calibrated integer attribution (rtl/attribution_model.py)

Features: rise in fire rate and in round-to-round correlation over the mean of the 6 reference windows recorded at the start. Window 1500 shots. Trained on symmetric, shift, both at +40/+100/+200% fire-rate rise at readout-error levels 0.5x, 1.0x, 2.0x of e0 = 1%, e1 = 2% (40 windows per condition); tested on all nine kinds at +30/+60/+150/+250% at 0.5x, 1.0x, 1.5x, 2.0x, 3.0x (30 windows per condition). Positive class = readout drift. The integer score is the one the RTL computes.

| readout-error level | test set | readout / physical windows | AUC float | AUC integer | accuracy float | accuracy integer | same decision |
|---|---|---|---|---|---|---|---|
| 0.5x | all kinds | 360 / 720 | 0.8897 | 0.8897 | 0.8889 | 0.8889 | 1.0000 |
| 0.5x | without reset | 360 / 600 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 1.0x | all kinds | 360 / 720 | 0.8936 | 0.8936 | 0.8889 | 0.8889 | 1.0000 |
| 1.0x | without reset | 360 / 600 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 1.5x | all kinds | 360 / 720 | 0.9015 | 0.9015 | 0.8648 | 0.8648 | 1.0000 |
| 1.5x | without reset | 360 / 600 | 0.9998 | 0.9998 | 0.9729 | 0.9729 | 1.0000 |
| 2.0x | all kinds | 360 / 720 | 0.8880 | 0.8880 | 0.8537 | 0.8537 | 1.0000 |
| 2.0x | without reset | 360 / 600 | 0.9883 | 0.9883 | 0.9604 | 0.9604 | 1.0000 |
| 3.0x | all kinds | 360 / 720 | 0.8206 | 0.8206 | 0.7630 | 0.7630 | 1.0000 |
| 3.0x | without reset | 360 / 600 | 0.9130 | 0.9130 | 0.8583 | 0.8583 | 1.0000 |

## Closed loop (frozen boundary, as ler_comparison.py; alarm from the drift monitor model)

| scenario | windows | alarmed | alarmed windows called readout | windows without alarm called readout |
|---|---|---|---|---|
| quiet_q1 | 43 | 0 | 0 | 0 |
| step_q1 | 43 | 29 | 29 | 0 |
| slow_q1 | 43 | 26 | 26 | 7 |
| physical_quiet_q1 | 43 | 2 | 0 | 0 |
| step_physical_q1 | 43 | 29 | 29 | 0 |
| real_q0 | 149 | 131 | 131 | 10 |
| real_q1 | 149 | 15 | 15 | 7 |
| real_q2 | 149 | 18 | 18 | 34 |

quiet_q1: no drift; step_q1/slow_q1: readout drift; physical_quiet_q1: physical-error ramp only; step_physical_q1: readout step and physical ramp together; real_q*: replayed IBM snapshots.

Integer coefficients for 1500-shot windows: bias = -4210063326858, af = -1183845805, at = 5898085 (scale 2^43).
