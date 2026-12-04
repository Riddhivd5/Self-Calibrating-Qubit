# Attribution RTL vs bit-exact model (rtl/attribution.v vs rtl/attribution_model.py)

RTL simulation with Icarus Verilog version 12.0 (stable) (). Every window's F, T, R, 80-bit score and decision compared. Simulation only.

| test | windows | results / expected | mismatches | overrun flag | clocks | windows decided readout | result |
|---|---|---|---|---|---|---|---|
| edges | 48 | 48 / 48 | 0 | 0 | 488,631 | 15 | pass |
| random | 48 | 48 / 48 | 0 | 0 | 495,515 | 16 | pass |
| stim | 72 | 72 / 72 | 0 | 0 | 556,034 | 32 | pass |
| max | 3 | 3 / 3 | 0 | 0 | 395,712 | 3 | pass |
| restart | 3 | 3 / 3 | 0 | 0 | 40,179 | 0 | pass |
| overrun | 6 | 1 / 0 | 0 | 1 | 16,154 | 0 | pass |

The overrun test sends windows shorter than one evaluation and passes when the overrun flag rises (its results are not compared).
