# Drift detector on the Arty A7-100T

Figure: `detector_figure.png` / `.pdf`, written by `headline_detector_figure.py` from the board files and `results/real149/real_event_checks.csv`.

## (a) Readout-vs-physical attribution (Stim-generated syndromes, scored on the board)

| readout-error level | set | readout / physical windows | AUC | board decision: true positive rate | false positive rate |
|---|---|---|---|---|---|
| 1x | all kinds | 180 / 360 | 0.894 | 1.000 | 0.167 |
| 2x | all kinds | 180 / 360 | 0.889 | 0.911 | 0.167 |
| 1x | without reset | 180 / 300 | 1.000 | 1.000 | 0.000 |
| 2x | without reset | 180 / 300 | 0.989 | 0.911 | 0.000 |

## (b)-(d) Alarms on the replayed real data (frozen boundary)

Event: misassignment at the boundary frozen at the first snapshot above twice its baseline (labelled IQ points; baseline from snapshots 1-10, which are not scored). Alarm: the board's monitor, which uses syndromes only and compares with reference windows taken at the first snapshot.

| qubit | alarms, all snapshots | event snapshots alarmed | event onsets alarmed | scored snapshots without event alarmed | alarmed, misassignment >= 1.3x first value | alarmed, below 1.3x |
|---|---|---|---|---|---|---|
| q0 | 133 / 149 (89%) | 3 / 3 (100%) | 1 / 1 (100%) | 124 / 135 (92%) | 129 / 132 (98%) | 4 / 17 (24%) |
| q1 | 15 / 149 (10%) | 15 / 17 (88%) | 6 / 8 (75%) | 0 / 121 (0%) | 14 / 16 (88%) | 1 / 133 (1%) |
| q2 | 23 / 149 (15%) | 4 / 5 (80%) | 3 / 4 (75%) | 18 / 133 (14%) | 20 / 37 (54%) | 3 / 112 (3%) |

## Alarms and IBM calibration changes

IBM change: the backend's reported readout_error of the qubit differs from the previous snapshot (steps 1-148).

| qubit | alarmed at a change | alarmed elsewhere | Fisher exact p |
|---|---|---|---|
| q0 | 41 / 46 (89%) | 92 / 102 (90%) | 1.00 |
| q1 | 3 / 47 (6%) | 12 / 101 (12%) | 0.39 |
| q2 | 7 / 46 (15%) | 16 / 102 (16%) | 1.00 |

## To say with the figure

- Reset errors cannot be told from readout errors in the syndromes; at 1x they are the only cause of the AUC below 1, at 2x some decay-drift windows are also missed.
- No association between the alarms and the IBM calibration changes was found on any of the three qubits. Do not claim that the detector fires on IBM recalibrations.
- On q0 the monitor alarms in most snapshots, mostly outside events: the misassignment stays above its value at the first snapshot, against which the monitor compares, while the event threshold is set from snapshots 1-10.
- The 1.3x split is a description added afterwards; the monitor's own threshold acts on the syndrome fire rate.
- Events are defined from the same IBM snapshots (labelled points); they are not an independent ground truth. Neighbouring snapshots are not independent, so the p values are indicative only.
