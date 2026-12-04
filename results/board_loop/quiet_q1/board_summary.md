# Board-in-the-loop run: quiet_q1, seed 200

Arty A7-100T on COM11, board clock 100.01 MHz. 43 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 190 / 64500 | 0.295 [0.256, 0.339] | frozen | 0.296 | 1.816 | 0 | 0 |
| periodic_24h | 187 / 64500 | 0.290 [0.251, 0.334] | periodic_24h | 0.291 | 1.809 | 0 | 0 |
| fast | 185 / 64500 | 0.287 [0.248, 0.331] | em_pi_fast_lag | 0.287 | 1.829 | 0 | 43 |
| gated | 186 / 64500 | 0.288 [0.250, 0.333] | gated_v5_lag | 0.288 | 1.819 | 0 | 43 |

Re-centring update on the board: 446-462 clocks per batch of 1500 points (4.46-4.62 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
