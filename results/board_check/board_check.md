# Board check: every reply of the board compared with rtl/board_model.py

Arty A7-100T on COM11, board clock 100.01 MHz. Timing fields of the status record are not compared.

| test | commands | bytes sent | reply bytes | wrong replies | result |
|---|---|---|---|---|---|
| protocol | 150 | 10,887 | 2,650 | 0 | pass |
| loop-gated | 105 | 44,540 | 1,818 | 0 | pass |
