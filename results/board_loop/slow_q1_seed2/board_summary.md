# Board-in-the-loop run: slow_q1, seed 202

Arty A7-100T on COM11, board clock 100.02 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 1065 / 64500 | 1.651 [1.556, 1.752] | frozen | 1.664 | 3.296 | 32 | 0 |
| periodic_24h | 164 / 64500 | 0.254 [0.218, 0.296] | periodic_24h | 0.257 | 1.869 | 0 | 0 |
| fast | 160 / 64500 | 0.248 [0.213, 0.290] | em_pi_fast_lag | 0.248 | 1.834 | 0 | 43 |
| gated | 165 / 64500 | 0.256 [0.220, 0.298] | gated_v5_lag | 0.256 | 1.865 | 0 | 43 |

Re-centring update on the board: 451-467 clocks per batch of 1500 points (4.51-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
