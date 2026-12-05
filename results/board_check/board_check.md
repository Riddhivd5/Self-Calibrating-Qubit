# Board check: every reply of the board compared with rtl/board_model.py

Arty A7-100T on COM11, board clock 100.00 MHz. Timing fields of the status record are not compared.

| test | commands | bytes sent | reply bytes | wrong replies | result |
|---|---|---|---|---|---|
| protocol | 125 | 10,637 | 2,805 | 0 | pass |
| loop-gated | 80 | 44,290 | 1,873 | 0 | pass |
