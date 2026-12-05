# Generator validation

Written by `generator_validation.py` (same statistics as `analysis/validate_lienhard.py` and `notebooks/validate_generator.ipynb`). R = (separation / sigma)^2, sigma along the axis joining the two centroids, about each cloud's own mean.

## 1. Generator at t = 0 vs Lienhard et al. (2022), Table V

| | sqrt(R) | R | F_ach |
|---|---|---|---|
| Lienhard q1 | 5.18 | 26.82 | 0.995 |
| Lienhard q2 | 1.73 | 3.00 | 0.807 |
| Lienhard q3 | 5.38 | 28.93 | 0.996 |
| Lienhard q4 | 4.47 | 19.95 | 0.987 |
| Lienhard q5 | 5.80 | 33.61 | 0.998 |
| generator | 4.68 | 21.9 | 0.990 |

Inside the range of Lienhard's well-separated qubits (R 20.0-33.6): yes. Different device: the test is same regime, not identical.

## 2. Generator qubit profiles at t = 0 vs the 149 ibm_fez snapshots

| qubit | generator R | real R, median [range] | generator error | real error, median |
|---|---|---|---|---|
| q0 | 18.1 | 18.5 [9.7-32.1] | 1.67% | 2.00% |
| q1 | 17.1 | 18.9 [5.1-24.4] | 1.93% | 1.80% |
| q2 | 36.9 | 37.5 [26.9-43.6] | 0.11% | 0.45% |

Real errors on q0 and q2 sit above the generator's: real clouds have heavier-than-Gaussian tails; the generator's clouds are Gaussian at t = 0.

## 3. Drift over time: boundary-midpoint shift along the t = 0 centroid axis (cloud sigma)

In-sample: the generator's drift was fitted to these snapshots (`analysis/refit_generator.py`). Generator: 5 seeds pooled, 2000 shots per sample.

| qubit | real mean | real median abs | real max abs | generator mean | generator median abs | generator max abs |
|---|---|---|---|---|---|---|
| q0 | +0.23 | 0.24 | 0.34 | -0.05 | 0.06 | 0.18 |
| q1 | +0.03 | 0.05 | 0.46 | -0.13 | 0.14 | 0.84 |
| q2 | +0.08 | 0.10 | 0.46 | -0.09 | 0.09 | 0.29 |

Generator wander matches q2, is larger than real on q1, and misses the steady offset of q0. The real-replay results do not use the generator.
