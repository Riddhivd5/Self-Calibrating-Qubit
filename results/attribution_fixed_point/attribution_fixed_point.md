# Integer attribution (rtl/attribution_model.py) vs the float classifier

Window 1500 shots, 150 windows per condition; trained on symmetric, shift, both at +40/+100/+200% fire-rate rise, tested on all nine kinds at +30/+60/+150/+250% (as attribution_heldout.py; drift sizes from its results). Positive class = readout drift. Both classifiers see the same detection events.

| test set | readout / physical windows | AUC float | AUC integer | accuracy float | accuracy integer | same decision |
|---|---|---|---|---|---|---|
| all held-out conditions | 1800 / 3600 | 0.8979 | 0.8979 | 0.8830 | 0.8830 | 1.0000 |
| without the reset-error kind | 1800 / 3000 | 1.0000 | 1.0000 | 0.9933 | 0.9933 | 1.0000 |

Integer vs float features on all test windows: fire rate max |error| 2.78e-17, correlation max |error| 1.39e-17, asymmetry max relative error 8.84e-04.

Configuration: s = 9, M_k = [3243, 3288, 2411, 2363, 2267, 2337, 2355, 2295, 2355, 2402, 3280, 3248, 3461, 3406, 2911, 3032, 2900, 2836, 2816, 2916, 2948, 2971, 3447, 3468], coefficients (bias, af, at, ar) = (-17618524040854, -1657867734, 10041630, -55696) (scale 2^41).
