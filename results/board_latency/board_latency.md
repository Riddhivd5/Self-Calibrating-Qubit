# Classifier latency on the board

rtl/latency_test_top.v on an Arty A7-100T (100 MHz), 3 repeats of each run; judged by rtl/validate_latency_test.py. Written by latency_host.py.

| | point on every clock | random idle clocks |
|---|---|---|
| runs | 3 | 3 |
| points offered | 12,582,912 | 12,582,912 |
| results returned | 12,582,912 | 12,582,912 |
| coefficient updates | 741 | 945 |
| points that entered while an update was running | 343,332 | 328,290 |
| clocks from input to result, idle points (min-max) | 3-3 | 3-3 |
| clocks from input to result, points during an update (min-max) | 3-3 | 3-3 |
| results with wrong timing | 0 | 0 |
| timing differs from the frozen classifier | 0 | 0 |
| wrong decisions | 0 | 0 |
| coefficient changes outside upd_done | 0 | 0 |
| points taken while an update was computing, or overflow | 0 | 0 |
| update length (clocks) | 456-466 | 458-466 |

Control (one extra register behind the classifier outputs, switched on from the host):

| run | clocks from input to result, idle | clocks during an update | results with wrong timing | reported as late |
|---|---|---|---|---|
| control, point on every clock (repeat 1) | 4-4 | 4-4 | 2 | yes |
| control, random idle clocks (repeat 1) | 4-4 | 4-4 | 1,397,860 | yes |
| control, point on every clock (repeat 2) | 4-4 | 4-4 | 2 | yes |
| control, random idle clocks (repeat 2) | 4-4 | 4-4 | 1,397,860 | yes |
| control, point on every clock (repeat 3) | 4-4 | 4-4 | 2 | yes |
| control, random idle clocks (repeat 3) | 4-4 | 4-4 | 1,397,860 | yes |

All pass: True
