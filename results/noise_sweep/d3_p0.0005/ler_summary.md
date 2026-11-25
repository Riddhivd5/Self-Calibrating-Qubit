etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=3, physical error 0.0005  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.0005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.05050 [0.04991, 0.05110] | [0.04990, 0.05114] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.00811 [0.00787, 0.00835] | [0.00790, 0.00830] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.97 [+0.97, +0.97] | 1.00 (8) |
| periodic_24h | 0.01279 [0.01248, 0.01310] | [0.01259, 0.01296] | 516000 | 97.77% | +0.86 [+0.85, +0.87] | +0.86 [+0.86, +0.87] | 1.00 (8) |
| periodic_48h | 0.02148 [0.02109, 0.02188] | [0.02086, 0.02209] | 516000 | 97.13% | +0.66 [+0.64, +0.68] | +0.66 [+0.65, +0.69] | 0.00 (8) |
| oracle | 0.00663 [0.00641, 0.00685] | [0.00641, 0.00684] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.05776 [0.05713, 0.05840] | [0.05662, 0.05873] | 516000 | 94.57% | -0.17 [-0.20, -0.13] | -0.18 [-0.20, -0.14] | 0.00 (8) |
| em_pi | 0.00826 [0.00801, 0.00851] | [0.00801, 0.00853] | 516000 | 98.02% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| em_pi_fast | 0.00683 [0.00661, 0.00706] | [0.00663, 0.00703] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00821 [0.00797, 0.00846] | [0.00800, 0.00844] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.00682 [0.00660, 0.00705] | [0.00660, 0.00706] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00967 [0.00941, 0.00994] | [0.00939, 0.00998] | 516000 | 97.91% | +0.93 [+0.93, +0.94] | +0.93 [+0.93, +0.94] | 1.00 (8) |
| gated_v5_lag | 0.00821 [0.00796, 0.00846] | [0.00800, 0.00844] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |

frozen-vs-oracle LER gap: 4.387 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -4.369 [-4.438, -4.305]
- em_pi_fast - oracle: +0.020 [+0.011, +0.030]
- gated_v5 - em_pi_fast: -0.001 [-0.009, +0.006]
- em_pi_fast_lag - em_pi_fast: +0.138 [+0.125, +0.150]
- periodic_24h - em_pi_fast: +0.595 [+0.573, +0.622]
- em_pi - em_pi_fast: +0.142 [+0.132, +0.154]
- gated_v5 - em_pi: -0.144 [-0.154, -0.134]
- gated_v5_lag - em_pi_fast_lag: -0.000 [-0.006, +0.007]
- gated_v5_lag - em_pi_lag: -0.146 [-0.160, -0.134]
- em_pi_lag - em_pi_fast_lag: +0.146 [+0.137, +0.157]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.06

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.0005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.02376 [0.02335, 0.02418] | [0.02332, 0.02420] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.00668 [0.00647, 0.00691] | [0.00646, 0.00690] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.00683 [0.00661, 0.00706] | [0.00660, 0.00703] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +0.99] | 1.00 (8) |
| periodic_48h | 0.00728 [0.00705, 0.00751] | [0.00705, 0.00750] | 516000 | 98.10% | +0.96 [+0.95, +0.97] | +0.96 [+0.95, +0.97] | 1.00 (8) |
| oracle | 0.00663 [0.00641, 0.00685] | [0.00641, 0.00685] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.05279 [0.05218, 0.05340] | [0.05188, 0.05364] | 516000 | 94.74% | -1.69 [-1.76, -1.63] | -1.69 [-1.79, -1.61] | 0.00 (8) |
| em_pi | 0.00671 [0.00649, 0.00694] | [0.00647, 0.00694] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast | 0.00665 [0.00643, 0.00687] | [0.00642, 0.00685] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00664 [0.00642, 0.00687] | [0.00641, 0.00688] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| gated_v5 | 0.00672 [0.00650, 0.00694] | [0.00647, 0.00695] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00686 [0.00664, 0.00709] | [0.00656, 0.00714] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| gated_v5_lag | 0.00683 [0.00661, 0.00706] | [0.00654, 0.00711] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |

frozen-vs-oracle LER gap: 1.713 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -1.712 [-1.750, -1.672]
- em_pi_fast - oracle: +0.002 [-0.005, +0.008]
- gated_v5 - em_pi_fast: +0.007 [-0.001, +0.016]
- em_pi_fast_lag - em_pi_fast: -0.000 [-0.008, +0.006]
- periodic_24h - em_pi_fast: +0.018 [+0.013, +0.023]
- em_pi - em_pi_fast: +0.007 [-0.001, +0.016]
- gated_v5 - em_pi: +0.000 [-0.001, +0.002]
- gated_v5_lag - em_pi_fast_lag: +0.019 [+0.009, +0.030]
- gated_v5_lag - em_pi_lag: -0.003 [-0.006, -0.001]
- em_pi_lag - em_pi_fast_lag: +0.022 [+0.012, +0.033]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.02

