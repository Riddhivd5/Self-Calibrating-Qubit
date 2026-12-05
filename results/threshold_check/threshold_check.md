# Threshold of the noise model of the sweep (d = 5 vs d = 7)

Rotated surface code, circuit-level depolarising noise p, 2% readout flip before every measurement, d rounds, 300,000 shots per point, PyMatching from the circuit's own detector error model. LER in percent; one standard error is at most 0.05 points.

| p | LER d = 5 | LER d = 7 | d = 5 minus d = 7 |
|---|---|---|---|
| 0.006 | 3.209 | 2.801 | +0.408 |
| 0.0065 | 3.655 | 3.535 | +0.120 |
| 0.007 | 4.319 | 4.253 | +0.066 |
| 0.0075 | 4.966 | 5.044 | -0.078 |
| 0.008 | 5.559 | 6.030 | -0.472 |
| 0.0085 | 6.236 | 6.982 | -0.746 |
| 0.009 | 6.905 | 8.201 | -1.296 |

The curves cross at p = 0.0072 (linear interpolation of the difference).
