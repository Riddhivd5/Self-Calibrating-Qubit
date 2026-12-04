# Readout-vs-physical attribution on the board

Arty A7-100T on COM11, board clock 100.00 MHz. Stim windows of 1500 shots of each drift kind, tuned to fire-rate rises of +30%, +60%, +150%, +250% (drift sizes of attribution_heldout.py), streamed into the board as syndrome beats. The board computes the three features and the integer classifier score (rtl/attribution.v); the float classifier (logistic regression of rtl/validate_attribution_model.py) sees the same windows. Positive class = readout drift.

Board replies checked against the bit-exact model: 1472 commands, 0 mismatches.

| test set | readout / physical windows | AUC board | AUC float | accuracy board | accuracy float | same decision |
|---|---|---|---|---|---|---|
| all kinds | 240 / 480 | 0.8976 | 0.8967 | 0.8861 | 0.8861 | 1.0000 |
| without the reset-error kind | 240 / 400 | 1.0000 | 1.0000 | 0.9969 | 0.9969 | 1.0000 |

| kind | class | windows decided readout by the board |
|---|---|---|
| symmetric | readout | 80 / 80 |
| shift | readout | 80 / 80 |
| decay | readout | 78 / 80 |
| both | physical | 0 / 80 |
| data | physical | 0 / 80 |
| gate | physical | 0 / 80 |
| t1 | physical | 0 / 80 |
| dephasing | physical | 0 / 80 |
| reset | physical | 80 / 80 |
