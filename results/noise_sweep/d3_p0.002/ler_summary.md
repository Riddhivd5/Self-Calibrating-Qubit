etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=3, physical error 0.002  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.002.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.05998 [0.05934, 0.06063] | [0.05905, 0.06110] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.01270 [0.01240, 0.01301] | [0.01242, 0.01301] | 516000 | 98.08% | +0.97 [+0.97, +0.97] | +0.97 [+0.97, +0.97] | 1.00 (8) |
| periodic_24h | 0.01778 [0.01743, 0.01815] | [0.01741, 0.01813] | 516000 | 97.77% | +0.86 [+0.86, +0.87] | +0.87 [+0.86, +0.87] | 1.00 (8) |
| periodic_48h | 0.02762 [0.02717, 0.02807] | [0.02696, 0.02826] | 516000 | 97.13% | +0.66 [+0.65, +0.68] | +0.66 [+0.65, +0.68] | 0.00 (8) |
| oracle | 0.01114 [0.01085, 0.01143] | [0.01079, 0.01148] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.06835 [0.06767, 0.06905] | [0.06722, 0.06957] | 516000 | 94.57% | -0.17 [-0.20, -0.14] | -0.18 [-0.20, -0.15] | 0.00 (8) |
| em_pi | 0.01308 [0.01277, 0.01340] | [0.01285, 0.01334] | 516000 | 98.02% | +0.96 [+0.96, +0.96] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| em_pi_fast | 0.01126 [0.01098, 0.01155] | [0.01097, 0.01153] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.01291 [0.01261, 0.01323] | [0.01270, 0.01318] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.01128 [0.01099, 0.01157] | [0.01095, 0.01159] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_lag | 0.01461 [0.01429, 0.01495] | [0.01429, 0.01500] | 516000 | 97.91% | +0.93 [+0.92, +0.93] | +0.93 [+0.92, +0.94] | 1.00 (8) |
| gated_v5_lag | 0.01286 [0.01255, 0.01317] | [0.01258, 0.01319] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |

frozen-vs-oracle LER gap: 4.885 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -4.875 [-4.997, -4.770]
- em_pi_fast - oracle: +0.013 [+0.000, +0.023]
- gated_v5 - em_pi_fast: +0.002 [-0.005, +0.009]
- em_pi_fast_lag - em_pi_fast: +0.166 [+0.149, +0.183]
- periodic_24h - em_pi_fast: +0.652 [+0.637, +0.668]
- em_pi - em_pi_fast: +0.182 [+0.165, +0.199]
- gated_v5 - em_pi: -0.181 [-0.196, -0.167]
- gated_v5_lag - em_pi_fast_lag: -0.006 [-0.013, +0.002]
- gated_v5_lag - em_pi_lag: -0.176 [-0.193, -0.158]
- em_pi_lag - em_pi_fast_lag: +0.170 [+0.150, +0.188]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.05

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.002.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.03091 [0.03044, 0.03138] | [0.03049, 0.03129] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.01113 [0.01085, 0.01142] | [0.01084, 0.01139] | 516000 | 98.18% | +1.00 [+0.99, +1.01] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.01122 [0.01094, 0.01151] | [0.01090, 0.01153] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| periodic_48h | 0.01187 [0.01158, 0.01217] | [0.01153, 0.01224] | 516000 | 98.10% | +0.96 [+0.96, +0.97] | +0.96 [+0.95, +0.97] | 1.00 (8) |
| oracle | 0.01114 [0.01085, 0.01143] | [0.01080, 0.01149] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.06301 [0.06235, 0.06368] | [0.06195, 0.06403] | 516000 | 94.74% | -1.62 [-1.69, -1.55] | -1.66 [-1.71, -1.57] | 0.00 (8) |
| em_pi | 0.01128 [0.01100, 0.01157] | [0.01098, 0.01158] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast | 0.01114 [0.01086, 0.01143] | [0.01081, 0.01146] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.01] | 1.00 (8) |
| em_pi_fast_lag | 0.01114 [0.01086, 0.01143] | [0.01082, 0.01147] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| gated_v5 | 0.01128 [0.01099, 0.01157] | [0.01098, 0.01157] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.01140 [0.01112, 0.01170] | [0.01106, 0.01177] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| gated_v5_lag | 0.01139 [0.01110, 0.01168] | [0.01104, 0.01175] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |

frozen-vs-oracle LER gap: 1.977 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -1.976 [-2.031, -1.921]
- em_pi_fast - oracle: +0.001 [-0.007, +0.007]
- gated_v5 - em_pi_fast: +0.014 [+0.002, +0.026]
- em_pi_fast_lag - em_pi_fast: -0.000 [-0.008, +0.008]
- periodic_24h - em_pi_fast: +0.008 [+0.004, +0.012]
- em_pi - em_pi_fast: +0.014 [+0.003, +0.027]
- gated_v5 - em_pi: -0.001 [-0.002, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.025 [+0.011, +0.038]
- gated_v5_lag - em_pi_lag: -0.002 [-0.005, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.026 [+0.014, +0.039]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.01

