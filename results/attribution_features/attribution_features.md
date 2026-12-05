# Does per-ancilla asymmetry add to the attribution features of the RTL?

Protocol of `attribution_heldout.py` (d = 5, physical error 0.001, 1500-shot windows, 150 windows per condition, trained on symmetric, shift, both at +40/+100/+200% fire-rate rise, tested on held-out levels +30/+60/+150/+250% and on kinds never seen). AUC with 95% bootstrap interval over test windows; the difference is a paired bootstrap.

## all held-out conditions pooled (1800 readout, 3600 physical windows)

| features | AUC [95% CI] |
|---|---|
| correlation only | 0.858 [0.849, 0.868] |
| fire rate + correlation (RTL features) | 0.898 [0.890, 0.907] |
| correlation + asymmetry | 0.872 [0.863, 0.881] |
| all three | 0.898 [0.889, 0.906] |

All three minus the RTL's pair: -0.000 [-0.001, -0.000]

## without the reset-error kind (1800 readout, 3000 physical windows)

| features | AUC [95% CI] |
|---|---|
| correlation only | 0.941 [0.935, 0.947] |
| fire rate + correlation (RTL features) | 1.000 [1.000, 1.000] |
| correlation + asymmetry | 0.977 [0.974, 0.980] |
| all three | 1.000 [1.000, 1.000] |

All three minus the RTL's pair: +0.000 [+0.000, +0.000]

Largest absolute AUC difference between all three features and the RTL's pair, over the two pools: 0.0004.
