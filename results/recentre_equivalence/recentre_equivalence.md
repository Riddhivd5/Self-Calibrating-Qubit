# Re-centring block: clock-for-clock equivalence with the earlier version

Reference: rtl/recentre.v at commit c97f125. Every output compared on every clock (Icarus Verilog).

| test | clocks | mismatching clocks | updates | points accepted | overflow clocks | result |
|---|---|---|---|---|---|---|
| random | 3,000,000 | 0 | 3,170 | 435,220 | 372,561 | pass |
| worst case | 28,855,418 | 0 | 60 | 2,621,420 | 0 | pass |

Sensitivity of the worst-case test (each one-bit-narrower version must mismatch):

| narrowed version | first mismatch at clock | result |
|---|---|---|
| per-point sums 43 bits | 721,126 | caught |
| squared sum 48 bits | 23,084,806 | caught |
| denominator 27 bits | 721,250 | caught |

All pass: True
