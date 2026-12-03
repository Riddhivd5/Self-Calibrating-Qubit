# Whole-design RTL simulation (rtl/board_top.v)

RTL simulation with Icarus Verilog version 12.0 (stable) (), driven only through the serial pins. Every reply byte is compared with rtl/board_model.py (the two timing fields of the status record excepted). Simulation only: not run on the board, no timing closure.

| test | clocks per bit / host bit (ns) | commands | bytes sent | reply bytes | wrong replies | framing errors | result |
|---|---|---|---|---|---|---|---|
| protocol | 20 / 200 | 118 | 10,576 | 1,640 | 0 | 0 | pass |
| loop-gated | 20 / 200 | 76 | 44,250 | 1,373 | 0 | 0 | pass |
| loop-fast | 20 / 200 | 76 | 44,250 | 1,373 | 0 | 0 | pass |
| loop-periodic | 20 / 200 | 78 | 44,304 | 1,375 | 0 | 0 | pass |
| baud exact | 100 / 1000 | 24 | 6,737 | 225 | 0 | 0 | pass |
| baud 2% fast | 100 / 980 | 24 | 6,737 | 225 | 0 | 0 | pass |
| baud 2% slow | 100 / 1020 | 24 | 6,737 | 225 | 0 | 0 | pass |

Longest load or update measured by the design: 473 clocks.

## Closed-loop sessions (functional check only: 30 shots per window, too few for an error-rate result)

| mode | mean misassignment of the board's decisions (%) | alarmed steps |
|---|---|---|
| gated | 5.81 | 4 / 15 |
| fast | 6.08 | 6 / 15 |
| periodic (labelled reload every 6 steps) | 5.94 | 6 / 15 |
