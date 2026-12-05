# Readout-vs-physical attribution on the board (calibrated against reference windows)

Arty A7-100T on COM11, board clock 100.03 MHz. At each readout-error level (multiple of e0 = 1%, e1 = 2%) the board records 6 healthy reference windows; then Stim windows of 1500 shots of each drift kind, tuned to fire-rate rises of +30%, +60%, +150%, +250% (drift sizes of attribution_heldout.py), are streamed in as syndrome beats. The board computes the rises in fire rate and round-to-round correlation over its reference and the integer classifier score (rtl/attribution.v); the float classifier (rtl/validate_attribution_model.py) sees the same windows and the same reference. Positive class = readout drift.

Board replies checked against the bit-exact model: 2182 commands, 0 mismatches.

| readout-error level | test set | readout / physical windows | AUC board | AUC float | accuracy board | accuracy float | same decision |
|---|---|---|---|---|---|---|---|
| 1.0x | all kinds | 180 / 360 | 0.8937 | 0.8937 | 0.8889 | 0.8889 | 1.0000 |
| 1.0x | without reset | 180 / 300 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 2.0x | all kinds | 180 / 360 | 0.8894 | 0.8893 | 0.8593 | 0.8593 | 1.0000 |
| 2.0x | without reset | 180 / 300 | 0.9893 | 0.9893 | 0.9667 | 0.9667 | 1.0000 |

| kind | class | decided readout at 1.0x | decided readout at 2.0x |
|---|---|---|---|
| symmetric | readout | 60 / 60 | 60 / 60 |
| shift | readout | 60 / 60 | 60 / 60 |
| decay | readout | 60 / 60 | 44 / 60 |
| both | physical | 0 / 60 | 0 / 60 |
| data | physical | 0 / 60 | 0 / 60 |
| gate | physical | 0 / 60 | 0 / 60 |
| t1 | physical | 0 / 60 | 0 / 60 |
| dephasing | physical | 0 / 60 | 0 / 60 |
| reset | physical | 60 / 60 | 60 / 60 |
