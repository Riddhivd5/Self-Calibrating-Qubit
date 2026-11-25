etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=5, physical error 0.0035  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.0035.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.08284 [0.08210, 0.08360] | [0.08006, 0.08590] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.01357 [0.01326, 0.01389] | [0.01316, 0.01398] | 516000 | 98.08% | +0.96 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.02122 [0.02084, 0.02162] | [0.02063, 0.02178] | 516000 | 97.77% | +0.86 [+0.85, +0.87] | +0.86 [+0.85, +0.86] | 1.00 (8) |
| periodic_48h | 0.03564 [0.03513, 0.03614] | [0.03473, 0.03645] | 516000 | 97.13% | +0.66 [+0.64, +0.68] | +0.65 [+0.64, +0.68] | 0.00 (8) |
| oracle | 0.01104 [0.01076, 0.01133] | [0.01072, 0.01139] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.09138 [0.09060, 0.09217] | [0.08847, 0.09442] | 516000 | 94.57% | -0.12 [-0.15, -0.08] | -0.13 [-0.16, -0.08] | 0.00 (8) |
| em_pi | 0.01358 [0.01327, 0.01390] | [0.01312, 0.01404] | 516000 | 98.02% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| em_pi_fast | 0.01123 [0.01095, 0.01153] | [0.01087, 0.01161] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.01380 [0.01348, 0.01412] | [0.01328, 0.01430] | 516000 | 98.06% | +0.96 [+0.96, +0.96] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.01133 [0.01104, 0.01162] | [0.01097, 0.01169] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.01619 [0.01585, 0.01653] | [0.01558, 0.01681] | 516000 | 97.91% | +0.93 [+0.92, +0.93] | +0.93 [+0.92, +0.93] | 1.00 (8) |
| gated_v5_lag | 0.01389 [0.01357, 0.01421] | [0.01336, 0.01440] | 516000 | 98.06% | +0.96 [+0.96, +0.96] | +0.96 [+0.96, +0.96] | 1.00 (8) |

frozen-vs-oracle LER gap: 7.180 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -7.169 [-7.449, -6.904]
- em_pi_fast - oracle: +0.019 [+0.014, +0.024]
- gated_v5 - em_pi_fast: +0.009 [-0.000, +0.019]
- em_pi_fast_lag - em_pi_fast: +0.257 [+0.235, +0.280]
- periodic_24h - em_pi_fast: +0.998 [+0.956, +1.046]
- em_pi - em_pi_fast: +0.235 [+0.214, +0.253]
- gated_v5 - em_pi: -0.225 [-0.242, -0.208]
- gated_v5_lag - em_pi_fast_lag: +0.009 [+0.000, +0.017]
- gated_v5_lag - em_pi_lag: -0.230 [-0.249, -0.209]
- em_pi_lag - em_pi_fast_lag: +0.239 [+0.216, +0.260]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.04

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.0035.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.03668 [0.03617, 0.03719] | [0.03530, 0.03798] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.01115 [0.01087, 0.01144] | [0.01078, 0.01154] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.01140 [0.01112, 0.01170] | [0.01110, 0.01174] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| periodic_48h | 0.01197 [0.01168, 0.01227] | [0.01164, 0.01232] | 516000 | 98.10% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| oracle | 0.01104 [0.01076, 0.01133] | [0.01071, 0.01138] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.08314 [0.08239, 0.08390] | [0.07983, 0.08656] | 516000 | 94.74% | -1.81 [-1.91, -1.71] | -1.88 [-1.91, -1.76] | 0.00 (8) |
| em_pi | 0.01136 [0.01107, 0.01165] | [0.01103, 0.01169] | 516000 | 98.17% | +0.99 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| em_pi_fast | 0.01111 [0.01083, 0.01140] | [0.01076, 0.01149] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.01117 [0.01089, 0.01146] | [0.01081, 0.01156] | 516000 | 98.18% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| gated_v5 | 0.01136 [0.01107, 0.01165] | [0.01103, 0.01169] | 516000 | 98.17% | +0.99 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| em_pi_lag | 0.01148 [0.01119, 0.01177] | [0.01114, 0.01185] | 516000 | 98.16% | +0.98 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| gated_v5_lag | 0.01148 [0.01119, 0.01177] | [0.01114, 0.01185] | 516000 | 98.16% | +0.98 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |

frozen-vs-oracle LER gap: 2.564 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -2.554 [-2.664, -2.440]
- em_pi_fast - oracle: +0.007 [-0.002, +0.014]
- gated_v5 - em_pi_fast: +0.025 [+0.015, +0.034]
- em_pi_fast_lag - em_pi_fast: +0.006 [+0.002, +0.010]
- periodic_24h - em_pi_fast: +0.029 [+0.009, +0.047]
- em_pi - em_pi_fast: +0.025 [+0.015, +0.034]
- gated_v5 - em_pi: +0.000 [+0.000, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.031 [+0.019, +0.041]
- gated_v5_lag - em_pi_lag: +0.000 [+0.000, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.031 [+0.019, +0.041]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.00

