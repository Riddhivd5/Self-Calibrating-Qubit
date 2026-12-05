# Drift monitor on the real IBM data: dependence on the healthy reference

Frozen boundary (snapshot 0), bit-exact board model, seed 200, 1500 shots per window. Scored: snapshots 7-148. Events: results/real149/real_event_checks.csv. Written by monitor_reference_check.py.

| qubit | reference | alarms | event snapshots alarmed | event onsets alarmed | snapshots without event alarmed |
|---|---|---|---|---|---|
| q0 | board (first snapshot) | 130 / 142 (92%) | 3 / 3 (100%) | 1 / 1 (100%) | 127 / 139 (91%) |
| q0 | first snapshot | 128 / 142 (90%) | 3 / 3 (100%) | 1 / 1 (100%) | 125 / 139 (90%) |
| q0 | snapshots 1-6 | 3 / 142 (2%) | 3 / 3 (100%) | 1 / 1 (100%) | 0 / 139 (0%) |
| q1 | board (first snapshot) | 15 / 142 (11%) | 15 / 17 (88%) | 6 / 8 (75%) | 0 / 125 (0%) |
| q1 | first snapshot | 15 / 142 (11%) | 15 / 17 (88%) | 6 / 8 (75%) | 0 / 125 (0%) |
| q1 | snapshots 1-6 | 11 / 142 (8%) | 11 / 17 (65%) | 4 / 8 (50%) | 0 / 125 (0%) |
| q2 | board (first snapshot) | 23 / 142 (16%) | 4 / 5 (80%) | 3 / 4 (75%) | 19 / 137 (14%) |
| q2 | first snapshot | 18 / 142 (13%) | 4 / 5 (80%) | 3 / 4 (75%) | 14 / 137 (10%) |
| q2 | snapshots 1-6 | 14 / 142 (10%) | 4 / 5 (80%) | 3 / 4 (75%) | 10 / 137 (7%) |

- Board row: the Arty A7-100T runs of results/board_loop (reference at the first snapshot). The two model rows use this machine's Stim samples, which differ from the board run's; compare the model rows with each other.
- The snapshots 1-6 reference was chosen after the board results were seen: a sensitivity check, not a replacement.
- In use, a reference taken over the first hours after calibration means alarms start only after those hours.
