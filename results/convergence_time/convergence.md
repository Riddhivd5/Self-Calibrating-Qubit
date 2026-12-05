# Convergence time of the adaptive decision boundary after a step drift (step_q1)

Step of 1 cloud sigma at window 14 (t = 56 h). Each update uses 1500 unlabelled IQ points. k = updates after the step (k = 0: first window after onset, measured at the boundary from before any post-onset data). Recovery = 1 - (adaptive - reference) / (frozen - reference) of misassignment; convergence = first k from which recovery stays at or above the threshold for the rest of the run.

Board reference: the no-drift run of the same seed and arm (quiet_q1). Simulation reference: labelled recalibration every window (oracle).

| source | seed | arm | recovery k=0 | k=1 | k=2 | k=3 | updates to 90% | updates to 95% |
|---|---|---|---|---|---|---|---|---|
| board | 0 | fast | -1% | 89% | 98% | 99% | 2 | 2 |
| board | 0 | gated | 0% | 88% | 98% | 99% | 2 | 2 |
| board | 1 | fast | 2% | 103% | 97% | 98% | 1 | 1 |
| board | 1 | gated | 2% | 102% | 96% | 96% | 1 | 1 |
| board | 2 | fast | -1% | 73% | 96% | 99% | 2 | 2 |
| board | 2 | gated | 2% | 73% | 96% | 99% | 2 | 2 |
| simulation | 0 | fast | -1% | 88% | 97% | 98% | 2 | 2 |
| simulation | 0 | gated | 0% | 89% | 97% | 100% | 2 | 2 |
| simulation | 1 | fast | 2% | 104% | 96% | 100% | 1 | 1 |
| simulation | 1 | gated | 2% | 104% | 96% | 97% | 1 | 1 |
| simulation | 2 | fast | 0% | 75% | 95% | 99% | 2 | 3 |
| simulation | 2 | gated | 3% | 75% | 95% | 99% | 2 | 3 |
| simulation | 3 | fast | 7% | 95% | 101% | 100% | 1 | 1 |
| simulation | 3 | gated | 4% | 94% | 101% | 98% | 1 | 2 |
| simulation | 4 | fast | 16% | 83% | 99% | 98% | 2 | 26 |
| simulation | 4 | gated | 13% | 83% | 99% | 97% | 2 | 2 |
| simulation | 5 | fast | 7% | 94% | 99% | 100% | 1 | 2 |
| simulation | 5 | gated | 5% | 95% | 99% | 99% | 1 | 2 |
| simulation | 6 | fast | -6% | 81% | 92% | 103% | 2 | 3 |
| simulation | 6 | gated | -1% | 82% | 92% | 103% | 2 | 3 |
| simulation | 7 | fast | -1% | 84% | 101% | 100% | 2 | 2 |
| simulation | 7 | gated | -1% | 84% | 101% | 101% | 2 | 2 |

- board, fast: updates to 90% recovery: 2, 1, 2 (max 2)
- board, fast: updates to 95% recovery: 2, 1, 2 (max 2)
- board, gated: updates to 90% recovery: 2, 1, 2 (max 2)
- board, gated: updates to 95% recovery: 2, 1, 2 (max 2)
- simulation, fast: updates to 90% recovery: 2, 1, 2, 1, 2, 1, 2, 2 (max 2)
- simulation, fast: updates to 95% recovery: 2, 1, 3, 1, 26, 2, 3, 2 (max 26)
- simulation, gated: updates to 90% recovery: 2, 1, 2, 1, 2, 1, 2, 2 (max 2)
- simulation, gated: updates to 95% recovery: 2, 1, 3, 2, 2, 2, 3, 2 (max 3)

Hardware time per update on the board (Arty A7-100T, 100 MHz): 446-467 clocks (4.46-4.67 us), median 459, over 258 updates of the step runs.

Wall-clock to converge on a device = updates x (time to collect the update's IQ points + the update itself). The points are collected anyway by the running QEC cycle; at one readout per QEC round per channel, an update needs 1500 rounds (about 1.5 ms at an assumed 1 us round), and the update itself adds about 4.6 us. The round time is an assumption, not measured here.
