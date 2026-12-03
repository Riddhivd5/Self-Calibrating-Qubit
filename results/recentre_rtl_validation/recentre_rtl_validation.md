# RTL validation of the boundary re-centring (rtl/recentre.v)

RTL simulation with Icarus Verilog version 12.0 (stable) (). After every load and batch update the RTL centroids, discriminator coefficients and overflow flag are compared with the bit-exact model rtl/recentre_model.py. Simulation only: no board run, no timing numbers.

Total: 20,797,495 clocks, 1,801,622 points, 2,425 batch updates, 0 mismatches. All tests pass.

| test | points | updates | outputs (RTL / model) | centroids kept (low weight) | overflow outputs | mismatches | X or hang |
|---|---|---|---|---|---|---|---|
| edges | 1,121 | 45 | 68 / 68 | 38 | 1 | 0 | 0 |
| restart | 3,510 | 59 | 159 / 159 | 70 | 0 | 0 | 0 |
| random | 68,991 | 1169 | 1569 / 1569 | 1431 | 10 | 0 | 0 |
| sim | 387,000 | 258 | 264 / 264 | 0 | 0 | 0 | 0 |
| real | 1,341,000 | 894 | 900 / 900 | 0 | 0 | 0 | 0 |

Longest busy stretch (coefficients or batch update): 491 clocks.

## Q1.15 discriminator coefficients vs float centroid classifier (real points, boundary before each update)

| qubit | eta | labelled points | decisions that differ | misassignment float (%) | misassignment Q1.15 (%) |
|---|---|---|---|---|---|
| q0 | 0.3 | 298,000 | 1 | 2.0966 | 2.0963 |
| q0 | 0.9 | 298,000 | 3 | 2.1044 | 2.1047 |
| q1 | 0.3 | 298,000 | 7 | 2.2356 | 2.2366 |
| q1 | 0.9 | 298,000 | 7 | 2.2493 | 2.2490 |
| q2 | 0.3 | 298,000 | 0 | 0.5050 | 0.5050 |
| q2 | 0.9 | 298,000 | 0 | 0.5034 | 0.5034 |
