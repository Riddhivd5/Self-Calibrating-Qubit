# Board-in-the-loop run: real_q2, seed 200

Arty A7-100T on COM11, board clock 100.00 MHz. 149 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 3372 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 79 / 223500 | 0.035 [0.028, 0.044] | frozen | 0.035 | 0.506 | 23 | 0 |
| periodic_24h | 74 / 223500 | 0.033 [0.026, 0.042] | periodic_24h | 0.033 | 0.509 | 23 | 0 |
| fast | 77 / 223500 | 0.034 [0.028, 0.043] | em_pi_fast_lag | 0.034 | 0.505 | 21 | 149 |
| gated | 76 / 223500 | 0.034 [0.027, 0.043] | gated_v5_lag | 0.034 | 0.504 | 22 | 149 |

Re-centring update on the board: 475-480 clocks per batch of 1500 points (4.75-4.80 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
