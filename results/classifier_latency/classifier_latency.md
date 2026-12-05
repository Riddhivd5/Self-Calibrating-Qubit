# Classifier latency while the boundary is re-centred

Simulation of rtl/discriminator.v with rtl/recentre.v, wired as in rtl/board_top.v, 100 MHz clock (Icarus Verilog). 1500 points per update, eta 0.3. Written by rtl/validate_classifier_latency.py.

| | point on every clock | random idle clocks |
|---|---|---|
| points classified | 399,999 | 299,442 |
| results returned | 399,999 | 299,442 |
| coefficient updates | 23 | 22 |
| points classified while an update was computing | 10,644 | 7,662 |
| clocks with result timing other than 3 clocks | 0 | 0 |
| clocks with timing other than the frozen classifier's | 0 | 0 |
| decisions other than sign(aI+bQ+c) at the input's coefficients | 0 | 0 |
| coefficient changes outside upd_done | 0 | 0 |
| decisions that differ from the frozen classifier | 6,433 | 4,847 |
| points taken by the re-centring block | 35,396 | 34,387 |
| update length (clocks) | 459-465 | 459-465 |
| result | pass | pass |

Control (classifier with one extra register stage, random idle clocks): 150,182 clocks with wrong result timing, caught.

- Classification takes 3 clocks (30 ns at 100 MHz) whether or not an update is running.
- The re-centring block needs several clocks per point and accepts none while computing an update. With a point on every clock it took 35,396 of 399,999 (1 in 11.3). Points it does not take are still classified.
- Simulation only: on the board the classify and update commands arrive one after another over the serial port.

All pass: True
