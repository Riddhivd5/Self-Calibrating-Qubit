etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=3, physical error 0.0035  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.0035.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.07101 [0.07031, 0.07171] | [0.06882, 0.07396] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.01954 [0.01917, 0.01992] | [0.01900, 0.02010] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.97 [+0.97, +0.97] | 1.00 (8) |
| periodic_24h | 0.02518 [0.02476, 0.02561] | [0.02467, 0.02579] | 516000 | 97.77% | +0.86 [+0.86, +0.87] | +0.86 [+0.86, +0.87] | 1.00 (8) |
| periodic_48h | 0.03560 [0.03510, 0.03611] | [0.03493, 0.03639] | 516000 | 97.13% | +0.67 [+0.65, +0.68] | +0.67 [+0.64, +0.68] | 0.00 (8) |
| oracle | 0.01782 [0.01746, 0.01818] | [0.01734, 0.01835] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.07958 [0.07884, 0.08032] | [0.07628, 0.08351] | 516000 | 94.57% | -0.16 [-0.19, -0.13] | -0.16 [-0.18, -0.15] | 0.00 (8) |
| em_pi | 0.02006 [0.01968, 0.02044] | [0.01947, 0.02062] | 516000 | 98.02% | +0.96 [+0.95, +0.96] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| em_pi_fast | 0.01795 [0.01759, 0.01832] | [0.01744, 0.01849] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.01976 [0.01938, 0.02014] | [0.01918, 0.02038] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| gated_v5 | 0.01801 [0.01765, 0.01837] | [0.01749, 0.01852] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.02184 [0.02144, 0.02224] | [0.02119, 0.02257] | 516000 | 97.91% | +0.92 [+0.92, +0.93] | +0.92 [+0.92, +0.93] | 1.00 (8) |
| gated_v5_lag | 0.01980 [0.01942, 0.02018] | [0.01922, 0.02041] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.96] | 1.00 (8) |

frozen-vs-oracle LER gap: 5.319 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -5.310 [-5.558, -5.118]
- em_pi_fast - oracle: +0.013 [+0.007, +0.021]
- gated_v5 - em_pi_fast: +0.005 [-0.005, +0.015]
- em_pi_fast_lag - em_pi_fast: +0.181 [+0.165, +0.194]
- periodic_24h - em_pi_fast: +0.723 [+0.695, +0.751]
- em_pi - em_pi_fast: +0.210 [+0.199, +0.222]
- gated_v5 - em_pi: -0.205 [-0.222, -0.189]
- gated_v5_lag - em_pi_fast_lag: +0.004 [-0.003, +0.011]
- gated_v5_lag - em_pi_lag: -0.204 [-0.223, -0.187]
- em_pi_lag - em_pi_fast_lag: +0.208 [+0.191, +0.226]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.05

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.0035.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.03987 [0.03934, 0.04041] | [0.03818, 0.04189] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.01778 [0.01742, 0.01814] | [0.01724, 0.01834] | 516000 | 98.18% | +1.00 [+1.00, +1.01] | +1.00 [+1.00, +1.01] | 1.00 (8) |
| periodic_24h | 0.01792 [0.01756, 0.01828] | [0.01741, 0.01846] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_48h | 0.01873 [0.01836, 0.01910] | [0.01824, 0.01924] | 516000 | 98.10% | +0.96 [+0.95, +0.96] | +0.96 [+0.95, +0.97] | 1.00 (8) |
| oracle | 0.01782 [0.01746, 0.01818] | [0.01737, 0.01832] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.07507 [0.07435, 0.07579] | [0.07189, 0.07868] | 516000 | 94.74% | -1.60 [-1.66, -1.54] | -1.61 [-1.68, -1.54] | 0.00 (8) |
| em_pi | 0.01789 [0.01754, 0.01826] | [0.01736, 0.01846] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.01] | 1.00 (8) |
| em_pi_fast | 0.01778 [0.01743, 0.01815] | [0.01727, 0.01834] | 516000 | 98.18% | +1.00 [+1.00, +1.01] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.01781 [0.01745, 0.01817] | [0.01731, 0.01834] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| gated_v5 | 0.01789 [0.01754, 0.01826] | [0.01736, 0.01846] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.01] | 1.00 (8) |
| em_pi_lag | 0.01807 [0.01771, 0.01843] | [0.01753, 0.01864] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| gated_v5_lag | 0.01807 [0.01771, 0.01843] | [0.01753, 0.01864] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |

frozen-vs-oracle LER gap: 2.205 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -2.205 [-2.361, -2.071]
- em_pi_fast - oracle: -0.003 [-0.013, +0.007]
- gated_v5 - em_pi_fast: +0.011 [-0.002, +0.022]
- em_pi_fast_lag - em_pi_fast: +0.002 [-0.004, +0.009]
- periodic_24h - em_pi_fast: +0.013 [+0.007, +0.019]
- em_pi - em_pi_fast: +0.011 [-0.002, +0.022]
- gated_v5 - em_pi: +0.000 [+0.000, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.026 [+0.013, +0.039]
- gated_v5_lag - em_pi_lag: +0.000 [+0.000, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.026 [+0.013, +0.039]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.00

