# Board-in-the-loop run: physical_quiet_q1, seed 200

Arty A7-100T on COM11, board clock 100.01 MHz. 43 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 354 / 64500 | 0.549 [0.495, 0.609] | frozen | 0.550 | 1.816 | 2 | 0 |
| periodic_24h | 350 / 64500 | 0.543 [0.489, 0.602] | periodic_24h | 0.547 | 1.809 | 2 | 0 |
| fast | 351 / 64500 | 0.544 [0.490, 0.604] | em_pi_fast_lag | 0.544 | 1.829 | 2 | 43 |
| gated | 349 / 64500 | 0.541 [0.487, 0.601] | gated_v5_lag | 0.543 | 1.820 | 2 | 43 |

Re-centring update on the board: 446-462 clocks per batch of 1500 points (4.46-4.62 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
