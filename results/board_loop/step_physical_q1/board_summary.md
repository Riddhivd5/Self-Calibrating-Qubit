# Board-in-the-loop run: step_physical_q1, seed 200

Arty A7-100T on COM11, board clock 100.01 MHz. 43 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 4074 / 64500 | 6.316 [6.131, 6.507] | frozen | 6.352 | 4.905 | 29 | 0 |
| periodic_24h | 750 / 64500 | 1.163 [1.083, 1.248] | periodic_24h | 1.171 | 2.186 | 6 | 0 |
| fast | 444 / 64500 | 0.688 [0.627, 0.755] | em_pi_fast_lag | 0.688 | 1.951 | 4 | 43 |
| gated | 443 / 64500 | 0.687 [0.626, 0.754] | gated_v5_lag | 0.688 | 1.943 | 4 | 43 |

Re-centring update on the board: 446-467 clocks per batch of 1500 points (4.46-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
