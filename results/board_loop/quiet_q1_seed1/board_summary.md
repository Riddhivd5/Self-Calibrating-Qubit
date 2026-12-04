# Board-in-the-loop run: quiet_q1, seed 201

Arty A7-100T on COM11, board clock 100.00 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 172 / 64500 | 0.267 [0.230, 0.310] | frozen | 0.268 | 1.764 | 0 | 0 |
| periodic_24h | 179 / 64500 | 0.278 [0.240, 0.321] | periodic_24h | 0.278 | 1.767 | 0 | 0 |
| fast | 176 / 64500 | 0.273 [0.235, 0.316] | em_pi_fast_lag | 0.276 | 1.756 | 0 | 43 |
| gated | 171 / 64500 | 0.265 [0.228, 0.308] | gated_v5_lag | 0.264 | 1.762 | 0 | 43 |

Re-centring update on the board: 446-462 clocks per batch of 1500 points (4.46-4.62 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
