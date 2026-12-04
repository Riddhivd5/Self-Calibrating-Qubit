# Board-in-the-loop run: real_q0, seed 200

Arty A7-100T on COM11, board clock 100.00 MHz. 149 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 3372 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 1101 / 223500 | 0.493 [0.464, 0.523] | frozen | 0.492 | 2.193 | 133 | 0 |
| periodic_24h | 975 / 223500 | 0.436 [0.410, 0.464] | periodic_24h | 0.436 | 2.076 | 107 | 0 |
| fast | 1019 / 223500 | 0.456 [0.429, 0.485] | em_pi_fast_lag | 0.456 | 2.077 | 100 | 149 |
| gated | 1008 / 223500 | 0.451 [0.424, 0.480] | gated_v5_lag | 0.452 | 2.076 | 100 | 149 |

Re-centring update on the board: 468-475 clocks per batch of 1500 points (4.68-4.75 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
