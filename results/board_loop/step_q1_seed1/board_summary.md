# Board-in-the-loop run: step_q1, seed 201

Arty A7-100T on COM11, board clock 100.01 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1033 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 3370 / 64500 | 5.225 [5.056, 5.399] | frozen | 5.257 | 4.845 | 29 | 0 |
| periodic_24h | 620 / 64500 | 0.961 [0.889, 1.040] | periodic_24h | 0.964 | 2.175 | 4 | 0 |
| fast | 311 / 64500 | 0.482 [0.432, 0.539] | em_pi_fast_lag | 0.485 | 1.876 | 2 | 43 |
| gated | 309 / 64500 | 0.479 [0.429, 0.535] | gated_v5_lag | 0.478 | 1.884 | 2 | 43 |

Re-centring update on the board: 448-467 clocks per batch of 1500 points (4.48-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
