etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=5, physical error 0.002  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.002.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.06294 [0.06228, 0.06361] | [0.06115, 0.06483] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.00701 [0.00678, 0.00724] | [0.00683, 0.00719] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.01322 [0.01291, 0.01353] | [0.01271, 0.01379] | 516000 | 97.77% | +0.86 [+0.85, +0.87] | +0.86 [+0.85, +0.88] | 1.00 (8) |
| periodic_48h | 0.02492 [0.02450, 0.02535] | [0.02408, 0.02586] | 516000 | 97.13% | +0.66 [+0.63, +0.68] | +0.66 [+0.63, +0.68] | 0.00 (8) |
| oracle | 0.00508 [0.00489, 0.00528] | [0.00501, 0.00515] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.07139 [0.07069, 0.07210] | [0.06936, 0.07368] | 516000 | 94.57% | -0.15 [-0.18, -0.11] | -0.15 [-0.17, -0.13] | 0.00 (8) |
| em_pi | 0.00682 [0.00660, 0.00704] | [0.00666, 0.00699] | 516000 | 98.02% | +0.97 [+0.97, +0.97] | +0.97 [+0.97, +0.97] | 1.00 (8) |
| em_pi_fast | 0.00519 [0.00500, 0.00539] | [0.00511, 0.00528] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00710 [0.00688, 0.00734] | [0.00687, 0.00736] | 516000 | 98.06% | +0.97 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |
| gated_v5 | 0.00519 [0.00500, 0.00539] | [0.00511, 0.00528] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00873 [0.00848, 0.00899] | [0.00840, 0.00914] | 516000 | 97.91% | +0.94 [+0.93, +0.94] | +0.94 [+0.93, +0.94] | 1.00 (8) |
| gated_v5_lag | 0.00709 [0.00687, 0.00733] | [0.00687, 0.00737] | 516000 | 98.06% | +0.97 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |

frozen-vs-oracle LER gap: 5.786 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -5.781 [-5.961, -5.598]
- em_pi_fast - oracle: +0.011 [+0.005, +0.017]
- gated_v5 - em_pi_fast: +0.000 [-0.005, +0.006]
- em_pi_fast_lag - em_pi_fast: +0.191 [+0.168, +0.219]
- periodic_24h - em_pi_fast: +0.803 [+0.752, +0.860]
- em_pi - em_pi_fast: +0.163 [+0.151, +0.179]
- gated_v5 - em_pi: -0.163 [-0.175, -0.151]
- gated_v5_lag - em_pi_fast_lag: -0.001 [-0.010, +0.008]
- gated_v5_lag - em_pi_lag: -0.164 [-0.179, -0.149]
- em_pi_lag - em_pi_fast_lag: +0.163 [+0.146, +0.183]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.05

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.002.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.02452 [0.02410, 0.02494] | [0.02355, 0.02554] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.00510 [0.00491, 0.00530] | [0.00501, 0.00520] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.00519 [0.00500, 0.00539] | [0.00508, 0.00529] | 516000 | 98.16% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| periodic_48h | 0.00557 [0.00537, 0.00577] | [0.00544, 0.00568] | 516000 | 98.10% | +0.97 [+0.97, +0.98] | +0.97 [+0.97, +0.98] | 1.00 (8) |
| oracle | 0.00508 [0.00489, 0.00528] | [0.00501, 0.00515] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.06226 [0.06160, 0.06292] | [0.06046, 0.06431] | 516000 | 94.74% | -1.94 [-2.02, -1.87] | -1.95 [-2.04, -1.87] | 0.00 (8) |
| em_pi | 0.00519 [0.00500, 0.00539] | [0.00509, 0.00530] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| em_pi_fast | 0.00506 [0.00487, 0.00526] | [0.00502, 0.00511] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.00509 [0.00490, 0.00529] | [0.00500, 0.00517] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| gated_v5 | 0.00520 [0.00501, 0.00540] | [0.00509, 0.00530] | 516000 | 98.17% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| em_pi_lag | 0.00530 [0.00510, 0.00550] | [0.00517, 0.00543] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +0.99] | 1.00 (8) |
| gated_v5_lag | 0.00530 [0.00511, 0.00551] | [0.00519, 0.00543] | 516000 | 98.16% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +0.99] | 1.00 (8) |

frozen-vs-oracle LER gap: 1.944 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -1.943 [-2.045, -1.853]
- em_pi_fast - oracle: -0.002 [-0.006, +0.003]
- gated_v5 - em_pi_fast: +0.014 [+0.005, +0.022]
- em_pi_fast_lag - em_pi_fast: +0.003 [-0.003, +0.008]
- periodic_24h - em_pi_fast: +0.013 [+0.002, +0.022]
- em_pi - em_pi_fast: +0.013 [+0.004, +0.022]
- gated_v5 - em_pi: +0.001 [+0.000, +0.002]
- gated_v5_lag - em_pi_fast_lag: +0.021 [+0.011, +0.031]
- gated_v5_lag - em_pi_lag: +0.001 [+0.000, +0.002]
- em_pi_lag - em_pi_fast_lag: +0.020 [+0.009, +0.031]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.00

