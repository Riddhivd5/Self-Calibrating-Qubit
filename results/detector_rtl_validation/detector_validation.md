# RTL validation of the syndrome drift monitor (rtl/fire_rate_detector.v)

RTL simulation with Icarus Verilog version 12.0 (stable) (); every window the RTL completes is compared with the bit-exact model rtl/detector_model.py (window count, armed flag, alarm, threshold). Simulation only: no board run, no resource or timing numbers.

Total: 11,047,771 clock cycles, 944 windows, 71 calibrations, 0 mismatches. All tests pass.

| test | clock cycles | windows (RTL / model) | armed | alarms | calibrations | count / armed / alarm / threshold mismatches | X outputs |
|---|---|---|---|---|---|---|---|
| stim | 347,013 | 46 / 46 | 40 | 15 | 1 | 0 / 0 / 0 / 0 | 0 |
| random | 405,178 | 780 / 780 | 420 | 249 | 60 | 0 / 0 / 0 / 0 | 0 |
| edges | 10,519 | 30 / 30 | 12 | 6 | 3 | 0 / 0 / 0 / 0 | 0 |
| reset | 7,521 | 17 / 17 | 5 | 0 | 2 | 0 / 0 / 0 / 0 | 0 |
| long | 10,272,327 | 31 / 31 | 7 | 3 | 4 | 0 / 0 / 0 / 0 | 0 |
| busy | 5,213 | 40 / 40 | 31 | 0 | 1 | 0 / 0 / 0 / 0 | 0 |

## Stim windows (d = 5, physical error 0.001, 1500 shots, 120 detectors, 24 bits per beat)

| readout error | windows | event counts | alarms |
|---|---|---|---|
| 0.01 (first 6 = reference) | 16 | 5437-5861 | 0 |
| 0.011 | 5 | 5744-5997 | 0 |
| 0.012 | 5 | 6183-6354 | 0 |
| 0.013 | 5 | 6495-6822 | 0 |
| 0.015 | 5 | 7384-7538 | 5 |
| 0.02 | 5 | 8838-9350 | 5 |
| 0.03 | 5 | 12474-13073 | 5 |

## Integer model vs float alarm (adaptive_boundary_v5.ControllerV5)

- Random reference sets: 460,000 windows, 463 disagreements, of which 463 are exact ties (the count lies exactly on the 1.3x or z = 3 boundary; the float version rounds 0.3 to 0.30000000000000004 and alarms there, the integer version applies the strict '>' exactly).
- Stim windows: 40 windows, 0 disagreements.

## Notes

- No DSP multiplier: one bit-serial multiplier is shared by all calibration products. The threshold search takes under 2000 clocks; windows that end during it are reported unarmed (test 'busy').
- start must be asserted with det_valid low on that cycle and the two before it, so no beat is in flight.
- Attribution features (round-to-round correlation, per-ancilla asymmetry) are not in this RTL yet.
