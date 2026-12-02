# Fixed-point boundary update (rtl/recentre_model.py) vs float EM+pi (adaptive_boundary_v5.em_step)

Same unlabelled points for both, update after update. Centroid difference in cloud standard deviations; misassignment in %, mean over steps, on labelled points the update never sees. Formats: see the header of rtl/recentre_model.py.

| data | case | eta | steps | max centroid difference (sigma) | misassignment frozen | float | fixed | largest per-step difference (pp) |
|---|---|---|---|---|---|---|---|---|
| real | q0 | 0.3 | 149 | 0.0025 | 2.227 | 2.089 | 2.088 | 0.100 |
| real | q0 | 0.9 | 149 | 0.0039 | 2.227 | 2.087 | 2.087 | 0.050 |
| real | q1 | 0.3 | 149 | 0.0025 | 2.246 | 2.176 | 2.176 | 0.050 |
| real | q1 | 0.9 | 149 | 0.0029 | 2.246 | 2.127 | 2.126 | 0.050 |
| real | q2 | 0.3 | 149 | 0.0040 | 0.498 | 0.503 | 0.502 | 0.050 |
| real | q2 | 0.9 | 149 | 0.0043 | 0.498 | 0.503 | 0.502 | 0.050 |
| simulated | q0 seed 200 |1> 0.5 | 0.3 | 43 | 0.0008 | 8.566 | 7.297 | 7.295 | 0.034 |
| simulated | q0 seed 200 |1> 0.1 | 0.3 | 43 | 0.0110 | 8.566 | 7.574 | 7.565 | 0.101 |
| simulated | q0 seed 201 |1> 0.5 | 0.3 | 43 | 0.0010 | 10.992 | 7.867 | 7.864 | 0.033 |
| simulated | q0 seed 201 |1> 0.1 | 0.3 | 43 | 0.0113 | 10.992 | 8.206 | 8.205 | 0.136 |
| simulated | q1 seed 200 |1> 0.5 | 0.3 | 43 | 0.0011 | 7.436 | 4.232 | 4.231 | 0.034 |
| simulated | q1 seed 200 |1> 0.1 | 0.3 | 43 | 0.0131 | 7.436 | 4.561 | 4.560 | 0.139 |
| simulated | q1 seed 201 |1> 0.5 | 0.3 | 43 | 0.0011 | 10.550 | 4.110 | 4.108 | 0.035 |
| simulated | q1 seed 201 |1> 0.1 | 0.3 | 43 | 0.0136 | 10.550 | 4.544 | 4.551 | 0.163 |
| simulated | q2 seed 200 |1> 0.5 | 0.3 | 43 | 0.0016 | 0.247 | 0.175 | 0.175 | 0.000 |
| simulated | q2 seed 200 |1> 0.1 | 0.3 | 43 | 0.0150 | 0.247 | 0.177 | 0.177 | 0.066 |
| simulated | q2 seed 201 |1> 0.5 | 0.3 | 43 | 0.0016 | 0.364 | 0.203 | 0.203 | 0.000 |
| simulated | q2 seed 201 |1> 0.1 | 0.3 | 43 | 0.0150 | 0.364 | 0.211 | 0.209 | 0.035 |

Largest centroid difference over all cases: 0.0150 sigma.

Ranges for the RTL: largest |alpha|, |beta|, |gamma| = 10,555,755 (161.1 at FRAC 16, 25 bits signed); largest |alpha I + beta Q + gamma << 15| needs 38 bits signed.

This checks the integer model against the float algorithm. The re-centring RTL does not exist yet; when it does, it must match recentre_model.py bit for bit.
