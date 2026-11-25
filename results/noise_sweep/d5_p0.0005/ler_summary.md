etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=5, physical error 0.0005  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.0005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.04502 [0.04445, 0.04558] | [0.04403, 0.04615] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.00358 [0.00342, 0.00374] | [0.00345, 0.00373] | 516000 | 98.08% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.00812 [0.00788, 0.00837] | [0.00771, 0.00851] | 516000 | 97.77% | +0.86 [+0.85, +0.87] | +0.86 [+0.84, +0.87] | 1.00 (8) |
| periodic_48h | 0.01674 [0.01639, 0.01709] | [0.01575, 0.01772] | 516000 | 97.13% | +0.66 [+0.63, +0.68] | +0.65 [+0.62, +0.69] | 0.00 (8) |
| oracle | 0.00207 [0.00195, 0.00220] | [0.00193, 0.00222] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.05148 [0.05088, 0.05208] | [0.05026, 0.05290] | 516000 | 94.57% | -0.15 [-0.19, -0.11] | -0.15 [-0.17, -0.12] | 0.00 (8) |
| em_pi | 0.00332 [0.00317, 0.00348] | [0.00317, 0.00348] | 516000 | 98.02% | +0.97 [+0.97, +0.97] | +0.97 [+0.97, +0.97] | 1.00 (8) |
| em_pi_fast | 0.00219 [0.00206, 0.00232] | [0.00207, 0.00231] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00367 [0.00351, 0.00384] | [0.00349, 0.00389] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.00219 [0.00206, 0.00232] | [0.00205, 0.00232] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00472 [0.00454, 0.00491] | [0.00448, 0.00499] | 516000 | 97.91% | +0.94 [+0.93, +0.94] | +0.94 [+0.93, +0.94] | 1.00 (8) |
| gated_v5_lag | 0.00365 [0.00349, 0.00382] | [0.00346, 0.00387] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |

frozen-vs-oracle LER gap: 4.294 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -4.286 [-4.402, -4.180]
- em_pi_fast - oracle: +0.011 [+0.006, +0.017]
- gated_v5 - em_pi_fast: +0.000 [-0.004, +0.005]
- em_pi_fast_lag - em_pi_fast: +0.149 [+0.131, +0.167]
- periodic_24h - em_pi_fast: +0.592 [+0.556, +0.630]
- em_pi - em_pi_fast: +0.114 [+0.103, +0.124]
- gated_v5 - em_pi: -0.114 [-0.125, -0.102]
- gated_v5_lag - em_pi_fast_lag: -0.002 [-0.008, +0.004]
- gated_v5_lag - em_pi_lag: -0.107 [-0.118, -0.097]
- em_pi_lag - em_pi_fast_lag: +0.105 [+0.093, +0.118]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.05

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.0005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.01552 [0.01519, 0.01586] | [0.01506, 0.01602] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.00213 [0.00201, 0.00226] | [0.00201, 0.00226] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.00211 [0.00199, 0.00224] | [0.00198, 0.00227] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| periodic_48h | 0.00233 [0.00221, 0.00247] | [0.00218, 0.00250] | 516000 | 98.10% | +0.98 [+0.97, +0.99] | +0.98 [+0.97, +0.99] | 1.00 (8) |
| oracle | 0.00207 [0.00195, 0.00220] | [0.00194, 0.00222] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.04293 [0.04238, 0.04349] | [0.04189, 0.04416] | 516000 | 94.74% | -2.04 [-2.16, -1.92] | -2.07 [-2.14, -1.97] | 0.00 (8) |
| em_pi | 0.00221 [0.00208, 0.00234] | [0.00208, 0.00235] | 516000 | 98.17% | +0.99 [+0.99, +0.99] | +0.99 [+0.99, +0.99] | 1.00 (8) |
| em_pi_fast | 0.00210 [0.00198, 0.00223] | [0.00197, 0.00224] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00213 [0.00201, 0.00226] | [0.00200, 0.00230] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| gated_v5 | 0.00220 [0.00208, 0.00234] | [0.00208, 0.00235] | 516000 | 98.17% | +0.99 [+0.99, +0.99] | +0.99 [+0.99, +0.99] | 1.00 (8) |
| em_pi_lag | 0.00222 [0.00209, 0.00235] | [0.00208, 0.00237] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.99, +0.99] | 1.00 (8) |
| gated_v5_lag | 0.00221 [0.00209, 0.00234] | [0.00207, 0.00236] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.99, +0.99] | 1.00 (8) |

frozen-vs-oracle LER gap: 1.345 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -1.341 [-1.399, -1.291]
- em_pi_fast - oracle: +0.003 [+0.001, +0.005]
- gated_v5 - em_pi_fast: +0.011 [+0.006, +0.015]
- em_pi_fast_lag - em_pi_fast: +0.003 [-0.002, +0.009]
- periodic_24h - em_pi_fast: +0.002 [-0.003, +0.006]
- em_pi - em_pi_fast: +0.011 [+0.006, +0.015]
- gated_v5 - em_pi: -0.001 [-0.002, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.008 [+0.002, +0.014]
- gated_v5_lag - em_pi_lag: -0.001 [-0.002, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.009 [+0.002, +0.015]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.01

