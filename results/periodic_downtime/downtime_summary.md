# Periodic labelled recalibration with downtime vs label-free adaptation

Downtime per recalibration (T_cal) is assumed, not measured; it is swept. The QEC cycle is paused during recalibration; the label-free arms never pause. LER is per QEC shot (d = 5, physical error 0.001), pooled over runs and windows; adaptive arms are measured online (boundary from before each window's data).

## step_q1  (CONTROLLED: imposed common-mode displacement, no other readout drift (step: 1 sigma along the centroid axis, applied at one third of the run))

8 runs; run length 172.0 h; 43 windows x 1500 shots per run.

| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | downtime at 1 min | downtime at 10 min | downtime at 60 min |
|---|---|---|---|---|---|---|
| frozen | 0.0 | 5.068% | [4.962, 5.176] | 0.00% | 0.00% | 0.00% |
| periodic_4h | 42.0 | 0.270% | [0.259, 0.282] | 0.41% | 4.07% | 24.42% |
| periodic_8h | 21.0 | 0.269% | [0.258, 0.280] | 0.20% | 2.03% | 12.21% |
| periodic_12h | 14.0 | 0.431% | [0.417, 0.445] | 0.14% | 1.36% | 8.14% |
| periodic_24h | 7.0 | 0.951% | [0.914, 0.985] | 0.07% | 0.68% | 4.07% |
| periodic_48h | 3.0 | 1.907% | [1.836, 1.983] | 0.03% | 0.29% | 1.74% |
| periodic_96h | 1.0 | 1.949% | [1.920, 1.979] | 0.01% | 0.10% | 0.58% |
| adaptive, always on | 0.0 | 0.438% | [0.416, 0.460] | 0.00% | 0.00% | 0.00% |
| adaptive, detector-gated | 0.0 | 0.437% | [0.415, 0.460] | 0.00% | 0.00% | 0.00% |

Longest tested interval with LER no worse than the gated adaptive arm (0.437%): every 12 h (0.431%), i.e. 14.0 recalibrations per run = 0.14% downtime at 1 min, 1.36% downtime at 10 min, 8.14% downtime at 60 min.

Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): 4 h +0.167 [+0.143, +0.191]; 8 h +0.168 [+0.144, +0.193]; 12 h +0.006 [-0.010, +0.021]; 24 h -0.514 [-0.547, -0.484]; 48 h -1.470 [-1.549, -1.396]; 96 h -1.512 [-1.550, -1.474].

## slow_q1  (CONTROLLED: imposed common-mode displacement, no other readout drift (slow: 1 sigma along the centroid axis, reached linearly at the end of the run))

8 runs; run length 172.0 h; 43 windows x 1500 shots per run.

| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | downtime at 1 min | downtime at 10 min | downtime at 60 min |
|---|---|---|---|---|---|---|
| frozen | 0.0 | 1.825% | [1.774, 1.876] | 0.00% | 0.00% | 0.00% |
| periodic_4h | 42.0 | 0.270% | [0.259, 0.281] | 0.41% | 4.07% | 24.42% |
| periodic_8h | 21.0 | 0.272% | [0.261, 0.283] | 0.20% | 2.03% | 12.21% |
| periodic_12h | 14.0 | 0.274% | [0.259, 0.288] | 0.14% | 1.36% | 8.14% |
| periodic_24h | 7.0 | 0.279% | [0.266, 0.292] | 0.07% | 0.68% | 4.07% |
| periodic_48h | 3.0 | 0.307% | [0.290, 0.325] | 0.03% | 0.29% | 1.74% |
| periodic_96h | 1.0 | 0.463% | [0.441, 0.483] | 0.01% | 0.10% | 0.58% |
| adaptive, always on | 0.0 | 0.271% | [0.259, 0.283] | 0.00% | 0.00% | 0.00% |
| adaptive, detector-gated | 0.0 | 0.282% | [0.272, 0.291] | 0.00% | 0.00% | 0.00% |

Longest tested interval with LER no worse than the gated adaptive arm (0.282%): every 24 h (0.279%), i.e. 7.0 recalibrations per run = 0.07% downtime at 1 min, 0.68% downtime at 10 min, 4.07% downtime at 60 min.

Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): 4 h +0.012 [+0.005, +0.019]; 8 h +0.010 [+0.003, +0.019]; 12 h +0.008 [+0.001, +0.017]; 24 h +0.003 [-0.002, +0.008]; 48 h -0.025 [-0.035, -0.015]; 96 h -0.180 [-0.193, -0.167].

## real_q0  (REAL REPLAY: the IBM snapshots)

8 runs; run length 377.8 h; 149 windows x 1500 shots per run.

| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | downtime at 1 min | downtime at 10 min | downtime at 60 min |
|---|---|---|---|---|---|---|
| frozen | 0.0 | 0.498% | [0.492, 0.505] | 0.00% | 0.00% | 0.00% |
| periodic_4h | 59.0 | 0.435% | [0.428, 0.441] | 0.26% | 2.60% | 15.62% |
| periodic_8h | 34.0 | 0.444% | [0.435, 0.451] | 0.15% | 1.50% | 9.00% |
| periodic_12h | 27.0 | 0.448% | [0.440, 0.455] | 0.12% | 1.19% | 7.15% |
| periodic_24h | 14.0 | 0.437% | [0.430, 0.443] | 0.06% | 0.62% | 3.71% |
| periodic_48h | 7.0 | 0.442% | [0.433, 0.450] | 0.03% | 0.31% | 1.85% |
| periodic_96h | 3.0 | 0.447% | [0.440, 0.452] | 0.01% | 0.13% | 0.79% |
| adaptive, always on | 0.0 | 0.442% | [0.434, 0.450] | 0.00% | 0.00% | 0.00% |
| adaptive, detector-gated | 0.0 | 0.440% | [0.432, 0.448] | 0.00% | 0.00% | 0.00% |

Longest tested interval with LER no worse than the gated adaptive arm (0.440%): every 24 h (0.437%), i.e. 14.0 recalibrations per run = 0.06% downtime at 1 min, 0.62% downtime at 10 min, 3.71% downtime at 60 min.

Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): 4 h +0.005 [+0.002, +0.008]; 8 h -0.004 [-0.007, -0.000]; 12 h -0.008 [-0.011, -0.005]; 24 h +0.003 [+0.000, +0.006]; 48 h -0.002 [-0.006, +0.003]; 96 h -0.007 [-0.011, -0.002].

## real_q1  (REAL REPLAY: the IBM snapshots)

8 runs; run length 377.8 h; 149 windows x 1500 shots per run.

| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | downtime at 1 min | downtime at 10 min | downtime at 60 min |
|---|---|---|---|---|---|---|
| frozen | 0.0 | 0.892% | [0.884, 0.900] | 0.00% | 0.00% | 0.00% |
| periodic_4h | 59.0 | 0.759% | [0.745, 0.773] | 0.26% | 2.60% | 15.62% |
| periodic_8h | 34.0 | 0.867% | [0.857, 0.878] | 0.15% | 1.50% | 9.00% |
| periodic_12h | 27.0 | 0.881% | [0.872, 0.889] | 0.12% | 1.19% | 7.15% |
| periodic_24h | 14.0 | 0.963% | [0.953, 0.973] | 0.06% | 0.62% | 3.71% |
| periodic_48h | 7.0 | 1.050% | [1.042, 1.059] | 0.03% | 0.31% | 1.85% |
| periodic_96h | 3.0 | 1.012% | [1.000, 1.023] | 0.01% | 0.13% | 0.79% |
| adaptive, always on | 0.0 | 0.824% | [0.811, 0.838] | 0.00% | 0.00% | 0.00% |
| adaptive, detector-gated | 0.0 | 0.836% | [0.819, 0.852] | 0.00% | 0.00% | 0.00% |

Longest tested interval with LER no worse than the gated adaptive arm (0.836%): every 4 h (0.759%), i.e. 59.0 recalibrations per run = 0.26% downtime at 1 min, 2.60% downtime at 10 min, 15.62% downtime at 60 min.

Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): 4 h +0.077 [+0.070, +0.084]; 8 h -0.032 [-0.040, -0.021]; 12 h -0.045 [-0.059, -0.031]; 24 h -0.128 [-0.145, -0.110]; 48 h -0.215 [-0.230, -0.200]; 96 h -0.176 [-0.190, -0.162].

## real_q2  (REAL REPLAY: the IBM snapshots)

8 runs; run length 377.8 h; 149 windows x 1500 shots per run.

| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | downtime at 1 min | downtime at 10 min | downtime at 60 min |
|---|---|---|---|---|---|---|
| frozen | 0.0 | 0.034% | [0.031, 0.036] | 0.00% | 0.00% | 0.00% |
| periodic_4h | 59.0 | 0.033% | [0.030, 0.035] | 0.26% | 2.60% | 15.62% |
| periodic_8h | 34.0 | 0.033% | [0.031, 0.036] | 0.15% | 1.50% | 9.00% |
| periodic_12h | 27.0 | 0.033% | [0.030, 0.036] | 0.12% | 1.19% | 7.15% |
| periodic_24h | 14.0 | 0.033% | [0.031, 0.036] | 0.06% | 0.62% | 3.71% |
| periodic_48h | 7.0 | 0.033% | [0.030, 0.035] | 0.03% | 0.31% | 1.85% |
| periodic_96h | 3.0 | 0.033% | [0.030, 0.035] | 0.01% | 0.13% | 0.79% |
| adaptive, always on | 0.0 | 0.034% | [0.031, 0.036] | 0.00% | 0.00% | 0.00% |
| adaptive, detector-gated | 0.0 | 0.034% | [0.031, 0.036] | 0.00% | 0.00% | 0.00% |

Longest tested interval with LER no worse than the gated adaptive arm (0.034%): every 96 h (0.033%), i.e. 3.0 recalibrations per run = 0.01% downtime at 1 min, 0.13% downtime at 10 min, 0.79% downtime at 60 min.

Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): 4 h +0.001 [-0.000, +0.001]; 8 h +0.000 [-0.000, +0.001]; 12 h +0.000 [-0.000, +0.001]; 24 h +0.000 [-0.001, +0.001]; 48 h +0.001 [+0.000, +0.001]; 96 h +0.001 [+0.000, +0.002].

