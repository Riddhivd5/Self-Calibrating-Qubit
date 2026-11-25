etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=3, physical error 0.001  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.001.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.05306 [0.05246, 0.05368] | [0.05236, 0.05391] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.00964 [0.00938, 0.00991] | [0.00949, 0.00978] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.01428 [0.01396, 0.01460] | [0.01400, 0.01454] | 516000 | 97.77% | +0.86 [+0.86, +0.87] | +0.86 [+0.85, +0.87] | 1.00 (8) |
| periodic_48h | 0.02334 [0.02293, 0.02375] | [0.02271, 0.02403] | 516000 | 97.13% | +0.66 [+0.64, +0.68] | +0.66 [+0.65, +0.68] | 0.00 (8) |
| oracle | 0.00812 [0.00788, 0.00837] | [0.00796, 0.00828] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.06065 [0.06000, 0.06130] | [0.05957, 0.06158] | 516000 | 94.57% | -0.17 [-0.20, -0.14] | -0.18 [-0.19, -0.15] | 0.00 (8) |
| em_pi | 0.00978 [0.00952, 0.01005] | [0.00962, 0.00995] | 516000 | 98.02% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| em_pi_fast | 0.00820 [0.00796, 0.00845] | [0.00804, 0.00838] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00979 [0.00952, 0.01006] | [0.00964, 0.00994] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.00823 [0.00798, 0.00848] | [0.00810, 0.00836] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_lag | 0.01128 [0.01099, 0.01157] | [0.01110, 0.01145] | 516000 | 97.91% | +0.93 [+0.93, +0.93] | +0.93 [+0.93, +0.93] | 1.00 (8) |
| gated_v5_lag | 0.00973 [0.00946, 0.01000] | [0.00958, 0.00988] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.97] | 1.00 (8) |

frozen-vs-oracle LER gap: 4.495 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -4.489 [-4.565, -4.423]
- em_pi_fast - oracle: +0.008 [+0.000, +0.018]
- gated_v5 - em_pi_fast: +0.003 [-0.007, +0.011]
- em_pi_fast_lag - em_pi_fast: +0.159 [+0.146, +0.174]
- periodic_24h - em_pi_fast: +0.607 [+0.580, +0.634]
- em_pi - em_pi_fast: +0.158 [+0.143, +0.174]
- gated_v5 - em_pi: -0.156 [-0.169, -0.144]
- gated_v5_lag - em_pi_fast_lag: -0.006 [-0.014, +0.001]
- gated_v5_lag - em_pi_lag: -0.155 [-0.166, -0.144]
- em_pi_lag - em_pi_fast_lag: +0.149 [+0.131, +0.166]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.06

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=3, physical error 0.001.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.02578 [0.02535, 0.02621] | [0.02533, 0.02631] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.00808 [0.00784, 0.00833] | [0.00787, 0.00830] | 516000 | 98.18% | +1.00 [+1.00, +1.01] | +1.00 [+0.99, +1.01] | 1.00 (8) |
| periodic_24h | 0.00817 [0.00793, 0.00842] | [0.00794, 0.00839] | 516000 | 98.16% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_48h | 0.00864 [0.00839, 0.00889] | [0.00836, 0.00890] | 516000 | 98.10% | +0.97 [+0.96, +0.98] | +0.97 [+0.96, +0.98] | 1.00 (8) |
| oracle | 0.00812 [0.00788, 0.00837] | [0.00796, 0.00828] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.05522 [0.05460, 0.05585] | [0.05415, 0.05622] | 516000 | 94.74% | -1.67 [-1.73, -1.61] | -1.66 [-1.71, -1.62] | 0.00 (8) |
| em_pi | 0.00818 [0.00793, 0.00843] | [0.00792, 0.00841] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast | 0.00804 [0.00780, 0.00829] | [0.00785, 0.00823] | 516000 | 98.18% | +1.00 [+1.00, +1.01] | +1.00 [+1.00, +1.01] | 1.00 (8) |
| em_pi_fast_lag | 0.00809 [0.00785, 0.00834] | [0.00791, 0.00826] | 516000 | 98.18% | +1.00 [+1.00, +1.01] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| gated_v5 | 0.00819 [0.00795, 0.00844] | [0.00797, 0.00841] | 516000 | 98.17% | +1.00 [+0.99, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00829 [0.00805, 0.00854] | [0.00805, 0.00851] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |
| gated_v5_lag | 0.00829 [0.00805, 0.00855] | [0.00806, 0.00851] | 516000 | 98.16% | +0.99 [+0.98, +1.00] | +0.99 [+0.98, +1.00] | 1.00 (8) |

frozen-vs-oracle LER gap: 1.766 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -1.772 [-1.817, -1.736]
- em_pi_fast - oracle: -0.008 [-0.016, +0.001]
- gated_v5 - em_pi_fast: +0.015 [+0.001, +0.029]
- em_pi_fast_lag - em_pi_fast: +0.005 [-0.007, +0.016]
- periodic_24h - em_pi_fast: +0.013 [-0.000, +0.023]
- em_pi - em_pi_fast: +0.013 [-0.004, +0.029]
- gated_v5 - em_pi: +0.002 [+0.000, +0.005]
- gated_v5_lag - em_pi_fast_lag: +0.020 [+0.010, +0.031]
- gated_v5_lag - em_pi_lag: +0.000 [+0.000, +0.001]
- em_pi_lag - em_pi_fast_lag: +0.020 [+0.009, +0.031]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.01

