# Board-in-the-loop run: slow_q1, seed 200

Arty A7-100T on COM11, board clock 100.02 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1053 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 1245 / 64500 | 1.930 [1.827, 2.039] | frozen | 1.936 | 3.272 | 27 | 0 |
| periodic_24h | 191 / 64500 | 0.296 [0.257, 0.341] | periodic_24h | 0.296 | 1.827 | 0 | 0 |
| fast | 188 / 64500 | 0.291 [0.253, 0.336] | em_pi_fast_lag | 0.291 | 1.830 | 0 | 43 |
| gated | 190 / 64500 | 0.295 [0.256, 0.339] | gated_v5_lag | 0.293 | 1.836 | 0 | 43 |

Re-centring update on the board: 449-467 clocks per batch of 1500 points (4.49-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
