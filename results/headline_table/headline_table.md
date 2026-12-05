# Headline table

Written by `headline_table.py` from the result files named in its docstring. Nothing was re-run.

## A. Resources and latency per block (Vivado 2025.2, 100 MHz clock)

Artix-7: out-of-context place and route, xc7a100tcsg324-1, 100 MHz clock, Vivado 2025.2. In design: the placed and routed board design, xc7a100t, WNS 0.964 ns, WHS 0.013 ns, 5,612 LUT / 5,015 FF / 4 DSP / 1 BRAM tiles in total (including the UART and command logic of the test set-up); device 63,400 LUT. RFSoC: out-of-context place and route, xczu28dr-ffvg1517-2-e, 100 MHz clock, Vivado 2025.2, device 425,280 LUT. Fmax is estimated from the slack at the 100 MHz constraint (1000 / (10 - WNS)). FF, DSP and BRAM are the Artix-7 out-of-context values.

| Block | Scope | Artix-7 LUT (in design) | Artix-7 LUT, OOC (% of device) | FF | DSP | BRAM tiles | Fmax OOC (MHz) | RFSoC LUT, OOC (% of device) | RFSoC Fmax (MHz) | Latency |
|---|---|---|---|---|---|---|---|---|---|---|
| Classifier | per readout channel | 51 (0.08%) | 21 (0.03%) | 36 | 2 | 0 | 181.1 | 20 (0.005%) | 482.2 | 3 clocks = 30 ns, unchanged during updates |
| Boundary re-centring | per readout channel | 1,091 (1.72%) | 1,084 (1.71%) | 1021 | 2 | 0.5 | 116.8 | 1,093 (0.26%) | 258.1 | update 446-480 clocks = 4.46-4.80 us per 1500 points; off the readout path |
| Drift monitor | per surface-code patch (24 detectors, d = 5) | 1,118 (1.76%) | 1,053 (1.66%) | 932 | 0 | 0 | 151.8 | 1,030 (0.24%) | 303.4 | one decision per monitor window; off the readout path |
| Readout-vs-physical attribution | per surface-code patch (24 detectors, d = 5) | 2,389 (3.77%) | 2,383 (3.76%) | 1241 | 0 | 0.5 | 123.5 | 2,409 (0.57%) | 259.6 | one decision per monitor window; off the readout path |

## B. Behaviour on the Arty A7-100T (d = 5, physical error 0.001, 1500 shots per window)

| quantity | value |
|---|---|
| LER increase under a 1-sigma step (frozen vs healthy, 3 seeds pooled) | 18.9x (0.269% -> 5.079%) |
| Recovery of the drift-induced LER increase, step drift (gated / always fast / periodic 24 h) | 96.5% / 96.4% / 86.6% |
| Recovery, slow drift (gated / always fast / periodic 24 h) | 99.6% / 99.8% / 99.2% |
| Detection of the step (frozen boundary) | first window after onset in 7 of 7 runs, no alarm before onset; smallest window 50 shots = 250 QEC rounds |
| Updates to 90% / 95% recovery of misassignment after the step (board, 3 seeds, fast and gated) | 1-2 / 1-2 |
| Readout-vs-physical attribution AUC on the board (1x / 2x readout error; without reset errors) | 0.894 / 0.889; 1.000 / 0.989 |
| Board replies against the bit-exact model | 31,515 closed-loop commands, 0 mismatches; hardware check 205 commands, 0 wrong; attribution test 2,182 commands, 0 mismatches |
| Classifier latency during updates (RTL simulation) | 0 late clocks in 399,999 points, 10,644 of them during updates |

## Notes

- Healthy = the no-drift run (quiet_q1) of the same seeds. Recovery = (frozen - arm) / (frozen - healthy), errors pooled.
- One update uses 1500 unlabelled points: about 1500 QEC rounds at one readout per round per channel, about 1.5 ms at an assumed 1 us round (not measured), plus the update itself.
- The periodic arm's downtime is not in its LER; see results/periodic_downtime/.
- Monitor and attribution serve one surface-code patch; classifier and re-centring are needed once per readout channel.
