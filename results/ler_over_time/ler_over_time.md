# Logical error rate against wall-clock time (Arty A7-100T runs)

Figure: `ler_over_time.png` / `.pdf`, written by `headline_ler_figure.py` from `results/board_loop/`. d = 5, physical error 0.001, 1500 shots per window. Panels (a), (b): seeds 200-202 pooled per window. Panels (c)-(e): replayed real IBM drift, seed 200, 24 h bins. Shaded: 95% Wilson intervals of the frozen and gated arms.

## Totals over each whole run

| panel | arm | errors / shots | LER (%) [95% CI] |
|---|---|---|---|
| step_q1 | frozen | 9,827 / 193,500 | 5.079 [4.982, 5.177] |
| step_q1 | periodic_24h | 1,765 / 193,500 | 0.912 [0.871, 0.955] |
| step_q1 | fast | 860 / 193,500 | 0.444 [0.416, 0.475] |
| step_q1 | gated | 849 / 193,500 | 0.439 [0.410, 0.469] |
| slow_q1 | frozen | 3,474 / 193,500 | 1.795 [1.737, 1.855] |
| slow_q1 | periodic_24h | 544 / 193,500 | 0.281 [0.259, 0.306] |
| slow_q1 | fast | 526 / 193,500 | 0.272 [0.250, 0.296] |
| slow_q1 | gated | 533 / 193,500 | 0.275 [0.253, 0.300] |
| real_q0 | frozen | 1,101 / 223,500 | 0.493 [0.464, 0.523] |
| real_q0 | periodic_24h | 975 / 223,500 | 0.436 [0.410, 0.464] |
| real_q0 | fast | 1,019 / 223,500 | 0.456 [0.429, 0.485] |
| real_q0 | gated | 1,008 / 223,500 | 0.451 [0.424, 0.480] |
| real_q1 | frozen | 1,955 / 223,500 | 0.875 [0.837, 0.914] |
| real_q1 | periodic_24h | 2,138 / 223,500 | 0.957 [0.917, 0.998] |
| real_q1 | fast | 1,733 / 223,500 | 0.775 [0.740, 0.813] |
| real_q1 | gated | 1,819 / 223,500 | 0.814 [0.777, 0.852] |
| real_q2 | frozen | 79 / 223,500 | 0.035 [0.028, 0.044] |
| real_q2 | periodic_24h | 74 / 223,500 | 0.033 [0.026, 0.042] |
| real_q2 | fast | 77 / 223,500 | 0.034 [0.028, 0.043] |
| real_q2 | gated | 76 / 223,500 | 0.034 [0.027, 0.043] |

## To say with the figure

- The periodic arm needs labelled shots and stops the computation while it recalibrates; that downtime is not part of the logical error rate shown (see `results/periodic_downtime/`).
- The fast and gated arms nearly coincide.
- In (c)-(e) the intervals of the frozen and gated arms overlap in many bins, and each panel has its own vertical scale.
- Wall-clock time is the time of the drift scenario or of the recorded snapshots, not the duration of the board run.
