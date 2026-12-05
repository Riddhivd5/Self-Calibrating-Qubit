# Attribution RTL vs bit-exact model (rtl/attribution.v vs rtl/attribution_model.py)

RTL simulation with Icarus Verilog version 12.0 (stable) (). Every window's reference flag, F, T, dF, dT, 80-bit score and decision compared. Simulation only.

| test | windows | results / expected | mismatches | overrun flag | clocks | windows decided readout | result |
|---|---|---|---|---|---|---|---|
| edges | 108 | 108 / 108 | 0 | 0 | 969,131 | 13 | pass |
| random | 100 | 100 / 100 | 0 | 0 | 903,013 | 16 | pass |
| stim | 210 | 210 / 210 | 0 | 0 | 1,623,021 | 72 | pass |
| max | 15 | 15 / 15 | 0 | 0 | 2,517,740 | 2 | pass |
| restart | 13 | 13 / 13 | 0 | 0 | 120,764 | 0 | pass |
| overrun | 6 | 1 / 0 | 0 | 1 | 16,129 | 0 | pass |

The overrun test sends windows shorter than one evaluation and passes when the overrun flag rises (its results are not compared).
