"""
convergence_time.py  --  how many updates the adaptive boundary needs to recover from a step drift.

Board: results/board_loop/step_q1{,_seed1,_seed2} (3 seeds, arms fast and gated) with the healthy reference
results/board_loop/quiet_q1{,_seed1,_seed2} (same seed, same arm, no drift) and the frozen arm of the step run.
Simulation cross-check: results/closed_loop/controlled/ler_windows.csv, step_q1, 8 seeds, arms em_pi_fast_lag and
gated_v5_lag (the online software counterparts of the board's fast and gated arms); there the reference is the
oracle arm (labelled recalibration every window) because the 8-seed run has no quiet counterpart.

Recovery after k updates = 1 - (adaptive - reference) / (frozen - reference) of the misassignment in the k-th window after
the step (k = 0 is the first window after onset, measured at the boundary from before any post-onset data). Convergence
= the first k from which recovery stays at or above the threshold (90 % and 95 %) for every later window of the run.
Hardware time per update is the board's measured update_clocks at its 100 MHz clock.

Usage (repo root): python convergence_time.py --out-dir results/convergence_time
Outputs: convergence.md, convergence.csv (one row per source, seed, arm and window after onset).
"""
import argparse
import csv
import json
import os

import numpy as np

ONSET_STEP = 14          # step_q1: onset at one third of 168 h, windows every 4 h -> window 14 (t = 56 h)
THRESHOLDS = (0.90, 0.95)
POINTS_PER_UPDATE = 1500  # unlabelled IQ points per update (window)


def read(path):
    return list(csv.DictReader(open(path)))


def series(rows, arm, col="misassign", key="step"):
    s = {int(r[key]): float(r[col]) for r in rows if r["arm"] == arm}
    return np.array([s[i] for i in sorted(s)])


def converge(rec, thr):
    """First k with rec[j] >= thr for every j >= k; None if never."""
    ok = rec >= thr
    for k in range(len(rec)):
        if ok[k:].all():
            return k
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="results/convergence_time")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out, table, clocks = [], [], []
    # ---------------- board
    for seed, sfx in enumerate(("", "_seed1", "_seed2")):
        S = read(f"results/board_loop/step_q1{sfx}/board_steps.csv")
        Q = read(f"results/board_loop/quiet_q1{sfx}/board_steps.csv")
        fz = series(S, "frozen")[ONSET_STEP:]
        for arm in ("fast", "gated"):
            ad = series(S, arm)[ONSET_STEP:]
            ref = series(Q, arm)[ONSET_STEP:]
            rec = 1 - (ad - ref) / (fz - ref)
            clocks += [int(r["update_clocks"]) for r in S if r["arm"] == arm and r["updates"] not in ("", "0")]
            for k, x in enumerate(rec):
                out.append(dict(source="board", seed=seed, arm=arm, k=k, adaptive=ad[k], reference=ref[k], frozen=fz[k], recovery=x))
            table.append(("board", seed, arm, rec, [converge(rec, t) for t in THRESHOLDS]))
    # ---------------- simulation, 8 seeds
    W = [r for r in read("results/closed_loop/controlled/ler_windows.csv") if r["scenario"] == "step_q1"]
    for seed in sorted({int(r["run"]) for r in W}):
        R = [r for r in W if int(r["run"]) == seed]
        fz = series(R, "frozen")[ONSET_STEP:]
        ref = series(R, "oracle")[ONSET_STEP:]
        for arm, lab in (("em_pi_fast_lag", "fast"), ("gated_v5_lag", "gated")):
            ad = series(R, arm)[ONSET_STEP:]
            rec = 1 - (ad - ref) / (fz - ref)
            for k, x in enumerate(rec):
                out.append(dict(source="simulation", seed=seed, arm=lab, k=k, adaptive=ad[k], reference=ref[k], frozen=fz[k], recovery=x))
            table.append(("simulation", seed, lab, rec, [converge(rec, t) for t in THRESHOLDS]))
    with open(os.path.join(a.out_dir, "convergence.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    clk = np.array(clocks)
    L = ["# Convergence time of the adaptive decision boundary after a step drift (step_q1)", "",
         f"Step of 1 cloud sigma at window {ONSET_STEP} (t = 56 h). Each update uses {POINTS_PER_UPDATE} unlabelled IQ points. "
         "k = updates after the step (k = 0: first window after onset, measured at the boundary from before any post-onset data). "
         "Recovery = 1 - (adaptive - reference) / (frozen - reference) of misassignment; convergence = first k from which recovery "
         "stays at or above the threshold for the rest of the run.", "",
         "Board reference: the no-drift run of the same seed and arm (quiet_q1). Simulation reference: labelled recalibration every "
         "window (oracle).", "",
         "| source | seed | arm | recovery k=0 | k=1 | k=2 | k=3 | updates to 90% | updates to 95% |", "|---|---|---|---|---|---|---|---|---|"]
    for src, seed, arm, rec, cv in table:
        L.append(f"| {src} | {seed} | {arm} | " + " | ".join(f"{100 * x:.0f}%" for x in rec[:4]) + " | "
                 + " | ".join("never" if c is None else str(c) for c in cv) + " |")
    L.append("")
    for src in ("board", "simulation"):
        for arm in ("fast", "gated"):
            cv = [t[4] for t in table if t[0] == src and t[2] == arm]
            for i, thr in enumerate(THRESHOLDS):
                v = [c[i] for c in cv]
                L.append(f"- {src}, {arm}: updates to {100 * thr:.0f}% recovery: " + ", ".join("never" if x is None else str(x) for x in v)
                         + (f" (max {max(v)})" if None not in v else ""))
    L += ["", f"Hardware time per update on the board (Arty A7-100T, 100 MHz): {clk.min()}-{clk.max()} clocks "
              f"({clk.min() / 100:.2f}-{clk.max() / 100:.2f} us), median {np.median(clk):.0f}, over {len(clk)} updates of the step runs.",
          "",
          "Wall-clock to converge on a device = updates x (time to collect the update's IQ points + the update itself). The points are "
          "collected anyway by the running QEC cycle; at one readout per QEC round per channel, an update needs "
          f"{POINTS_PER_UPDATE} rounds (about {POINTS_PER_UPDATE / 1000:.1f} ms at an assumed 1 us round), and the update itself adds "
          f"about {np.median(clk) / 100:.1f} us. The round time is an assumption, not measured here."]
    open(os.path.join(a.out_dir, "convergence.md"), "w").write("\n".join(L) + "\n")
    json.dump(dict(onset_step=ONSET_STEP, thresholds=THRESHOLDS, points_per_update=POINTS_PER_UPDATE), open(os.path.join(a.out_dir, "run_config.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
