# Board-in-the-loop run: real_q1, seed 200

Arty A7-100T on COM11, board clock 100.01 MHz. 10 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 301 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 55 / 15000 | 0.367 [0.282, 0.477] | frozen | 0.367 | 1.730 | 0 | 0 |
| periodic_24h | 56 / 15000 | 0.373 [0.288, 0.484] | periodic_24h | 0.373 | 1.760 | 0 | 0 |
| fast | 52 / 15000 | 0.347 [0.264, 0.454] | em_pi_fast_lag | 0.347 | 1.730 | 0 | 10 |
| gated | 56 / 15000 | 0.373 [0.288, 0.484] | gated_v5_lag | 0.373 | 1.740 | 0 | 10 |

Re-centring update on the board: 467-472 clocks per batch of 1500 points (4.67-4.72 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
