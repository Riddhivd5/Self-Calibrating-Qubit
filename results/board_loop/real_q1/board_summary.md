# Board-in-the-loop run: real_q1, seed 200

Arty A7-100T on COM11, board clock 100.02 MHz. 149 steps, 1500 shots per window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 3372 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 1955 / 223500 | 0.875 [0.837, 0.914] | frozen | 0.875 | 2.279 | 15 | 0 |
| periodic_24h | 2138 / 223500 | 0.957 [0.917, 0.998] | periodic_24h | 0.957 | 2.313 | 15 | 0 |
| fast | 1733 / 223500 | 0.775 [0.740, 0.813] | em_pi_fast_lag | 0.776 | 2.269 | 13 | 149 |
| gated | 1819 / 223500 | 0.814 [0.777, 0.852] | gated_v5_lag | 0.815 | 2.296 | 12 | 149 |

Re-centring update on the board: 462-472 clocks per batch of 1500 points (4.62-4.72 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
