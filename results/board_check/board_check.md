# Board check: every reply of the board compared with rtl/board_model.py

Arty A7-100T on COM11, board clock 100.02 MHz. Timing fields of the status record are not compared.

| test | commands | bytes sent | reply bytes | wrong replies | result |
|---|---|---|---|---|---|
| protocol | 118 | 10,576 | 1,640 | 0 | pass |
| loop-gated | 76 | 44,250 | 1,373 | 0 | pass |
