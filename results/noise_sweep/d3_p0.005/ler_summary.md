etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=3, physical error 0.005  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.08649 [0.08573, 0.08726] | [0.08498, 0.08808] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.02745 [0.02700, 0.02790] | [0.02701, 0.02786] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.03382 [0.03333, 0.03432] | [0.03350, 0.03418] | 516000 | 97.77% | +0.86 [+0.86, +0.87] | +0.86 [+0.85, +0.87] | 1.00 (8) |
| periodic_48h | 0.04613 [0.04556, 0.04670] | [0.04554, 0.04669] | 516000 | 97.13% | +0.66 [+0.64, +0.68] | +0.66 [+0.64, +0.68] | 0.00 (8) |
| oracle | 0.02541 [0.02499, 0.02585] | [0.02501, 0.02585] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.09655 [0.09574, 0.09736] | [0.09502, 0.09827] | 516000 | 94.57% | -0.16 [-0.19, -0.14] | -0.18 [-0.19, -0.14] | 0.00 (8) |
| em_pi | 0.02805 [0.02761, 0.02851] | [0.02746, 0.02862] | 516000 | 98.02% | +0.96 [+0.95, +0.96] | +0.96 [+0.95, +0.96] | 1.00 (8) |
| em_pi_fast | 0.02562 [0.02519, 0.02606] | [0.02522, 0.02604] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.02761 [0.02717, 0.02806] | [0.02706, 0.02810] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.02577 [0.02534, 0.02621] | [0.02526, 0.02629] | 516000 | 98.15% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.03009 [0.02963, 0.03056] | [0.02934, 0.03073] | 516000 | 97.91% | +0.92 [+0.92, +0.93] | +0.92 [+0.92, +0.93] | 1.00 (8) |
| gated_v5_lag | 0.02773 [0.02729, 0.02818] | [0.02715, 0.02830] | 516000 | 98.05% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.96] | 1.00 (8) |

frozen-vs-oracle LER gap: 6.108 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -6.091 [-6.217, -5.965]
- em_pi_fast - oracle: +0.021 [+0.009, +0.033]
- gated_v5 - em_pi_fast: +0.015 [-0.001, +0.036]
- em_pi_fast_lag - em_pi_fast: +0.200 [+0.174, +0.226]
- periodic_24h - em_pi_fast: +0.820 [+0.786, +0.860]
- em_pi - em_pi_fast: +0.243 [+0.216, +0.272]
- gated_v5 - em_pi: -0.228 [-0.246, -0.211]
- gated_v5_lag - em_pi_fast_lag: +0.012 [-0.005, +0.029]
- gated_v5_lag - em_pi_lag: -0.237 [-0.254, -0.215]
- em_pi_lag - em_pi_fast_lag: +0.248 [+0.222, +0.275]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.04

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.05162 [0.05102, 0.05223] | [0.05067, 0.05256] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.02542 [0.02499, 0.02585] | [0.02498, 0.02585] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| periodic_24h | 0.02561 [0.02518, 0.02605] | [0.02512, 0.02606] | 516000 | 98.16% | +0.99 [+0.99, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| periodic_48h | 0.02663 [0.02619, 0.02707] | [0.02622, 0.02704] | 516000 | 98.10% | +0.95 [+0.95, +0.96] | +0.95 [+0.95, +0.96] | 1.00 (8) |
| oracle | 0.02541 [0.02499, 0.02585] | [0.02500, 0.02587] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.09159 [0.09081, 0.09238] | [0.09022, 0.09309] | 516000 | 94.74% | -1.53 [-1.58, -1.47] | -1.53 [-1.61, -1.45] | 0.00 (8) |
| em_pi | 0.02563 [0.02521, 0.02607] | [0.02521, 0.02609] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| em_pi_fast | 0.02536 [0.02494, 0.02580] | [0.02494, 0.02581] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.02540 [0.02498, 0.02583] | [0.02496, 0.02586] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.01] | 1.00 (8) |
| gated_v5 | 0.02563 [0.02521, 0.02607] | [0.02521, 0.02609] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| em_pi_lag | 0.02589 [0.02546, 0.02633] | [0.02541, 0.02637] | 516000 | 98.16% | +0.98 [+0.97, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| gated_v5_lag | 0.02589 [0.02546, 0.02633] | [0.02541, 0.02637] | 516000 | 98.16% | +0.98 [+0.97, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |

frozen-vs-oracle LER gap: 2.621 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -2.624 [-2.689, -2.567]
- em_pi_fast - oracle: -0.005 [-0.012, +0.002]
- gated_v5 - em_pi_fast: +0.027 [+0.011, +0.043]
- em_pi_fast_lag - em_pi_fast: +0.004 [-0.005, +0.013]
- periodic_24h - em_pi_fast: +0.025 [+0.013, +0.035]
- em_pi - em_pi_fast: +0.027 [+0.011, +0.043]
- gated_v5 - em_pi: +0.000 [+0.000, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.049 [+0.029, +0.069]
- gated_v5_lag - em_pi_lag: +0.000 [+0.000, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.049 [+0.029, +0.069]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.00

