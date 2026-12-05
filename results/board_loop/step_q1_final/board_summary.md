# Board-in-the-loop run: step_q1, seed 200

Arty A7-100T on COM11, board clock 100.02 MHz. 43 steps, 1500 shots (7500 QEC rounds) per monitor window, d = 5, physical error 0.001. The board classifies every point, runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.

Board replies checked against the bit-exact model: 1053 commands, 0 mismatches.

| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |
|---|---|---|---|---|---|---|---|
| frozen | 3378 / 64500 | 5.237 [5.068, 5.412] | frozen | 5.256 | 4.905 | 29 | 0 |
| periodic_24h | 540 / 64500 | 0.837 [0.770, 0.911] | periodic_24h | 0.840 | 2.186 | 4 | 0 |
| fast | 275 / 64500 | 0.426 [0.379, 0.480] | em_pi_fast_lag | 0.426 | 1.951 | 2 | 43 |
| gated | 277 / 64500 | 0.429 [0.382, 0.483] | gated_v5_lag | 0.429 | 1.943 | 2 | 43 |

Re-centring update on the board: 446-467 clocks per batch of 1500 points (4.46-4.67 us at 100.0 MHz).

Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the fixed-point update and, for gated, the alarm window (see board_host.py).
