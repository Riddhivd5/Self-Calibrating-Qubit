# Board-in-the-loop run: quiet_q1, seed 202

Arty A7-100T on COM11, board clock 100.02 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 159 / 64500 | 0.247 [0.211, 0.288] | frozen | 0.247 | 1.820 | 0 | 0 |
| periodic_24h | 157 / 64500 | 0.243 [0.208, 0.285] | periodic_24h | 0.243 | 1.832 | 0 | 0 |
| fast | 161 / 64500 | 0.250 [0.214, 0.291] | em_pi_fast_lag | 0.250 | 1.820 | 0 | 43 |
| gated | 162 / 64500 | 0.251 [0.215, 0.293] | gated_v5_lag | 0.253 | 1.808 | 0 | 43 |

Re-centring update on the board: 447-464 clocks per batch of 1500 points (4.47-4.64 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
