# Board-in-the-loop run: step_q1, seed 202

Arty A7-100T on COM11, board clock 100.00 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 3079 / 64500 | 4.774 [4.612, 4.941] | frozen | 4.800 | 4.878 | 29 | 0 |
| periodic_24h | 605 / 64500 | 0.938 [0.866, 1.015] | periodic_24h | 0.938 | 2.289 | 4 | 0 |
| fast | 274 / 64500 | 0.425 [0.377, 0.478] | em_pi_fast_lag | 0.425 | 1.973 | 2 | 43 |
| gated | 263 / 64500 | 0.408 [0.361, 0.460] | gated_v5_lag | 0.411 | 1.971 | 2 | 43 |

Re-centring update on the board: 447-467 clocks per batch of 1500 points (4.47-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
