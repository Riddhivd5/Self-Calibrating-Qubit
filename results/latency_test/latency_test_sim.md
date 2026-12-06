# Classifier latency test (rtl/latency_engine.v), simulation

rtl/latency_engine.v with rtl/discriminator.v and rtl/recentre.v, 100 MHz clock (Icarus Verilog), 524,288 points per run (the board runs 4,194,304), 1500 points per update, eta 0.3. Written by rtl/validate_latency_test.py.

## Clean runs

| | point on every clock | random idle clocks |
|---|---|---|
| points offered | 524,288 | 524,288 |
| results returned | 524,288 | 524,288 |
| coefficient updates | 30 | 39 |
| points that entered while an update was running | 13,897 | 13,463 |
| input-to-result clocks, idle points (min / max) | 3 / 3 | 3 / 3 |
| input-to-result clocks, points during an update (min / max) | 3 / 3 | 3 / 3 |
| results with wrong timing | 0 | 0 |
| timing differs from the frozen classifier | 0 | 0 |
| decisions other than sign(aI+bQ+c) at the input's coefficients | 0 | 0 |
| coefficient changes outside upd_done | 0 | 0 |
| points taken while an update was computing, or overflow | 0 | 0 |
| decisions that differ from the frozen classifier | 15,422 | 15,908 |
| points taken by the re-centring block | 46,400 | 59,105 |
| update length (clocks) | 459-465 | 456-465 |
| result | pass | pass |

## Control: one extra register behind the classifier outputs (switched on at start)

| | control, point on every clock | control, random idle clocks |
|---|---|---|
| results with wrong timing | 2 | 174,022 |
| input-to-result clocks, idle (min / max) | 4 / 4 | 4 / 4 |
| input-to-result clocks, during an update (min / max) | 4 / 4 | 4 / 4 |
| reported as late | yes | yes |

## Planted faults (random idle clocks); each must fail

| fault | wrong timing | wrong decisions | result |
|---|---|---|---|
| classifier with one extra register stage | 174,022 | 257,144 | caught |
| classifier that inverts its decision | 0 | 524,288 | caught |
| classifier that loses one result in a thousand | 512 | 0 | caught |

With a point on every clock the extra register shifts the whole stream, so the valid-pattern check only sees the first and last clock; the measured input-to-result clocks (4 instead of 3) are what show it.

## Serial-port top level (rtl/latency_test_top.v)

'P' answers A5 01: yes. 'T' returns 93 bytes (93 expected); decoded, they equal a direct engine run with 131,072 points and pass: yes.

All pass: True
