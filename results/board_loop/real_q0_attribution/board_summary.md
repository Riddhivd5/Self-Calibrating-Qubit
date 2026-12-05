# Board-in-the-loop run: real_q0, seed 200

Arty A7-100T on COM11, board clock 100.02 MHz. 149 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1689 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 1101 / 223500 | 0.493 [0.464, 0.523] | frozen | 0.492 | 2.193 | 133 | 0 |
| gated | 1008 / 223500 | 0.451 [0.424, 0.480] | gated_v5_lag | 0.452 | 2.076 | 100 | 149 |

Re-centring update on the board: 468-473 clocks per batch of 1500 points (4.68-4.73 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
