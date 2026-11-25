etas used (from adaptive_boundary_v5.csv): quiet 0.3, alarm 0.9; d=5, physical error 0.005  (NOTE: etas and the v5 alarm thresholds were tuned at d=5, p=0.001 and are NOT retuned here)

### step_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.10497 [0.10414, 0.10581] | [0.10268, 0.10742] | 516000 | 95.15% | - | - | - |
| periodic_12h | 0.02371 [0.02330, 0.02413] | [0.02327, 0.02426] | 516000 | 98.08% | +0.97 [+0.96, +0.97] | +0.97 [+0.96, +0.97] | 1.00 (8) |
| periodic_24h | 0.03280 [0.03231, 0.03329] | [0.03218, 0.03340] | 516000 | 97.77% | +0.86 [+0.85, +0.87] | +0.86 [+0.85, +0.87] | 1.00 (8) |
| periodic_48h | 0.04974 [0.04915, 0.05033] | [0.04884, 0.05060] | 516000 | 97.13% | +0.66 [+0.64, +0.67] | +0.66 [+0.63, +0.68] | 0.00 (8) |
| oracle | 0.02090 [0.02051, 0.02129] | [0.02044, 0.02143] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.11534 [0.11447, 0.11621] | [0.11256, 0.11862] | 516000 | 94.57% | -0.12 [-0.15, -0.10] | -0.13 [-0.14, -0.11] | 0.00 (8) |
| em_pi | 0.02421 [0.02380, 0.02463] | [0.02382, 0.02466] | 516000 | 98.02% | +0.96 [+0.96, +0.96] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| em_pi_fast | 0.02120 [0.02081, 0.02160] | [0.02075, 0.02169] | 516000 | 98.16% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.02398 [0.02357, 0.02441] | [0.02363, 0.02435] | 516000 | 98.06% | +0.96 [+0.96, +0.97] | +0.96 [+0.96, +0.96] | 1.00 (8) |
| gated_v5 | 0.02153 [0.02114, 0.02193] | [0.02100, 0.02202] | 516000 | 98.15% | +0.99 [+0.99, +0.99] | +0.99 [+0.99, +0.99] | 1.00 (8) |
| em_pi_lag | 0.02695 [0.02651, 0.02739] | [0.02639, 0.02750] | 516000 | 97.91% | +0.93 [+0.92, +0.93] | +0.93 [+0.92, +0.94] | 1.00 (8) |
| gated_v5_lag | 0.02426 [0.02385, 0.02469] | [0.02382, 0.02471] | 516000 | 98.05% | +0.96 [+0.96, +0.96] | +0.96 [+0.96, +0.96] | 1.00 (8) |

frozen-vs-oracle LER gap: 8.408 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -8.383 [-8.621, -8.152]
- em_pi_fast - oracle: +0.030 [+0.021, +0.040]
- gated_v5 - em_pi_fast: +0.032 [+0.019, +0.045]
- em_pi_fast_lag - em_pi_fast: +0.279 [+0.250, +0.307]
- periodic_24h - em_pi_fast: +1.159 [+1.107, +1.214]
- em_pi - em_pi_fast: +0.301 [+0.278, +0.324]
- gated_v5 - em_pi: -0.269 [-0.294, -0.243]
- gated_v5_lag - em_pi_fast_lag: +0.028 [+0.013, +0.041]
- gated_v5_lag - em_pi_lag: -0.269 [-0.296, -0.241]
- em_pi_lag - em_pi_fast_lag: +0.297 [+0.261, +0.325]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.03

### slow_q1
CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run).

8 run(s); 43 windows per run, 1500 shots per window, d=5, physical error 0.005.

| arm | pooled LER [95% Wilson CI, counts shots only] | [95% CI resampling runs] | shots | mean accuracy | gap recovered, pooled [95% bootstrap CI over runs] | median per run [IQR] | runs >= 0.8 |
|---|---|---|---|---|---|---|---|
| frozen | 0.05280 [0.05220, 0.05342] | [0.05156, 0.05403] | 516000 | 96.73% | - | - | - |
| periodic_12h | 0.02109 [0.02070, 0.02149] | [0.02062, 0.02159] | 516000 | 98.18% | +0.99 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| periodic_24h | 0.02138 [0.02099, 0.02178] | [0.02098, 0.02186] | 516000 | 98.16% | +0.98 [+0.98, +0.99] | +0.98 [+0.98, +0.99] | 1.00 (8) |
| periodic_48h | 0.02223 [0.02183, 0.02264] | [0.02173, 0.02284] | 516000 | 98.10% | +0.96 [+0.95, +0.97] | +0.95 [+0.95, +0.96] | 1.00 (8) |
| oracle | 0.02090 [0.02051, 0.02129] | [0.02044, 0.02144] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| moment_v1 | 0.10792 [0.10708, 0.10877] | [0.10508, 0.11121] | 516000 | 94.74% | -1.73 [-1.78, -1.66] | -1.76 [-1.80, -1.68] | 0.00 (8) |
| em_pi | 0.02131 [0.02092, 0.02171] | [0.02092, 0.02176] | 516000 | 98.17% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +0.99] | 1.00 (8) |
| em_pi_fast | 0.02094 [0.02055, 0.02133] | [0.02048, 0.02142] | 516000 | 98.18% | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | 1.00 (8) |
| em_pi_fast_lag | 0.02105 [0.02066, 0.02145] | [0.02061, 0.02154] | 516000 | 98.18% | +1.00 [+0.99, +1.00] | +0.99 [+0.99, +1.00] | 1.00 (8) |
| gated_v5 | 0.02131 [0.02092, 0.02171] | [0.02092, 0.02176] | 516000 | 98.17% | +0.99 [+0.98, +0.99] | +0.99 [+0.98, +0.99] | 1.00 (8) |
| em_pi_lag | 0.02157 [0.02118, 0.02197] | [0.02118, 0.02201] | 516000 | 98.16% | +0.98 [+0.98, +0.98] | +0.98 [+0.97, +0.98] | 1.00 (8) |
| gated_v5_lag | 0.02157 [0.02118, 0.02197] | [0.02118, 0.02201] | 516000 | 98.16% | +0.98 [+0.98, +0.98] | +0.98 [+0.97, +0.98] | 1.00 (8) |

frozen-vs-oracle LER gap: 3.191 percentage points

Paired LER differences (percentage points, 95% CI from the same resamples; negative = first arm better):
- em_pi_fast - frozen: -3.183 [-3.298, -3.067]
- em_pi_fast - oracle: +0.004 [-0.005, +0.013]
- gated_v5 - em_pi_fast: +0.037 [+0.027, +0.050]
- em_pi_fast_lag - em_pi_fast: +0.011 [+0.005, +0.016]
- periodic_24h - em_pi_fast: +0.044 [+0.038, +0.053]
- em_pi - em_pi_fast: +0.037 [+0.027, +0.050]
- gated_v5 - em_pi: +0.000 [+0.000, +0.000]
- gated_v5_lag - em_pi_fast_lag: +0.052 [+0.039, +0.066]
- gated_v5_lag - em_pi_lag: +0.000 [+0.000, +0.000]
- em_pi_lag - em_pi_fast_lag: +0.052 [+0.039, +0.066]

Labelled calibration cost per run (43 windows, 2000 labelled shots per recalibration; these are readout calibration shots, not QEC shots): periodic_12h 14.0 recalibration(s) = 28000 labelled shots (43.4% of the QEC shots); periodic_24h 7.0 recalibration(s) = 14000 labelled shots (21.7% of the QEC shots); periodic_48h 3.0 recalibration(s) = 6000 labelled shots (9.3% of the QEC shots); oracle 43.0 recalibration(s) = 86000 labelled shots (133.3% of the QEC shots). Downtime per recalibration is not modelled; oracle recalibrates every window and is an upper bound, not deployable. Label-free arms need none.
gated arm alarm fraction over all windows: 0.00

