"""
monitor_reference_check.py  --  how the drift monitor's alarms on the real IBM data depend on its healthy reference.

On the board runs (results/board_loop/real_q*), the monitor's reference is 6 windows taken at the first snapshot, right after
calibration. For q0 that snapshot has an unusually low misassignment, so the monitor alarms at most later snapshots. This
check repeats the frozen arm with the bit-exact board model (rtl/board_model.py through board_host.SimLink, no hardware)
for two references:
  first snapshot   as on the board: 6 windows from the labelled IQ points of snapshot 0
  snapshots 1-6    one window from each of snapshots 1 to 6
The boundary stays frozen at snapshot 0 in both. Only snapshots 7-148 are scored, so that neither reference has seen them.
Alarms are compared with the readout-error events of results/real149/real_event_checks.csv. All three qubits are run.

This alternative reference was chosen after the board results were seen; report it as a sensitivity check, next to the
board result, not in place of it. Stim samples with the same seed differ between machines, so both references are run here
on the same machine and compared with each other; the board's own alarms are listed for reference.

Usage (repo root): python monitor_reference_check.py --out-dir results/monitor_reference
Outputs: monitor_reference.md, monitor_reference.csv, run_config.json
"""
import argparse
import csv
import inspect
import json
import os
import platform
import sys
import types

import numpy as np

import board_host as bh

SCORED_FROM = 7
OLD = '''    for _ in range(v5.K_REF):                       # reference windows right after calibration, as in v5.reference_windows
        measure(hw0, smp, rng, s0["pool0"], s0["pool1"])'''
NEW = '''    for j in range(v5.K_REF):                       # reference windows from snapshots 1..K_REF
        sr = data["steps"][1 + j]
        measure(hw0, smp, rng, sr["pool0"], sr["pool1"])'''


def later_reference_run_arm():
    src = inspect.getsource(bh.run_arm)
    if src.count(OLD) != 1:
        sys.exit("board_host.run_arm has changed: the reference loop was not found exactly once")
    ns = dict(vars(bh))
    exec(compile(src.replace(OLD, NEW), "run_arm_later_reference", "exec"), ns)
    return ns["run_arm"]


def run(scenario, arm_fn):
    import adaptive_boundary_v5 as v5
    import ler_comparison as lc
    a = types.SimpleNamespace(data_dir="data", win=v5.WIN)
    sa = bh.scenario_args(a)
    cfg = lc.scenarios(sa)[scenario]
    seed = lc.TEST0
    data = lc.build_data(cfg, seed, 0, sa)
    p1_at = cfg["p1"] if callable(cfg["p1"]) else (lambda i, n: cfg["p1"])
    data["scale"] = bh.data_scale(data, p1_at)
    cache = {}
    hws = lambda pp: cache.setdefault(round(pp, 5), lc.HW(pp))
    hw0 = hws(v5.P_PHYS)
    board = bh.Board(bh.SimLink())
    log = []
    arm_fn(board, "frozen", data, cfg, seed, hw0, hws, lc.design_matcher(data), lc.read_etas("adaptive_boundary_v5.csv"),
           len(data["steps"]), log, a.win)
    if board.mismatches:
        sys.exit(f"{scenario}: model replies disagree with the model check ({board.mismatches})")
    return log


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "monitor_reference"))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join("results", "real149", "real_event_checks.csv")) as f:
        ev = list(csv.DictReader(f))
    arms = {"first snapshot": bh.run_arm, "snapshots 1-6": later_reference_run_arm()}
    rows, table = [], []
    for q in range(3):
        e = [r for r in ev if r["qubit"] in (str(q), f"q{q}")]
        event = np.array([r["event"] == "1" for r in e])
        with open(os.path.join("results", "board_loop", f"real_q{q}", "board_steps.csv")) as f:
            brd = np.array([r["alarm"] == "1" for r in csv.DictReader(f) if r["arm"] == "frozen"])
        res = {}
        for name, fn in arms.items():
            log = run(f"real_q{q}", fn)
            res[name] = np.array([r["alarm"] == 1 for r in log])
            for r in log:
                rows.append([f"q{q}", name, r["step"], f"{r['t']:.3f}", r["alarm"], r["armed"], f"{r['fire']:.6f}", int(event[r["step"]])])
        sc = np.arange(len(event)) >= SCORED_FROM
        onset = event & ~np.r_[False, event[:-1]]
        for name, al in [("board (first snapshot)", brd)] + list(res.items()):
            table.append([f"q{q}", name, int(al[sc].sum()), int(sc.sum()), int((al & event)[sc].sum()), int(event[sc].sum()),
                          int((al & onset)[sc].sum()), int(onset[sc].sum()), int((al & ~event)[sc].sum()), int((~event)[sc].sum())])
    with open(os.path.join(a.out_dir, "monitor_reference.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["qubit", "reference", "snapshot", "hours", "alarm", "armed", "fire_rate", "event"])
        w.writerows(rows)
    fr = lambda k, n: f"{k} / {n} ({100 * k / n:.0f}%)" if n else "0 / 0"
    L = ["# Drift monitor on the real IBM data: dependence on the healthy reference", "",
         "Frozen boundary (snapshot 0), bit-exact board model, seed 200, 1500 shots per window. Scored: snapshots "
         f"{SCORED_FROM}-148. Events: results/real149/real_event_checks.csv. Written by monitor_reference_check.py.", "",
         "| qubit | reference | alarms | event snapshots alarmed | event onsets alarmed | snapshots without event alarmed |",
         "|---|---|---|---|---|---|"]
    L += [f"| {t[0]} | {t[1]} | {fr(t[2], t[3])} | {fr(t[4], t[5])} | {fr(t[6], t[7])} | {fr(t[8], t[9])} |" for t in table]
    L += ["", "- Board row: the Arty A7-100T runs of results/board_loop (reference at the first snapshot). The two model rows use "
          "this machine's Stim samples, which differ from the board run's; compare the model rows with each other.",
          "- The snapshots 1-6 reference was chosen after the board results were seen: a sensitivity check, not a replacement.",
          "- In use, a reference taken over the first hours after calibration means alarms start only after those hours."]
    with open(os.path.join(a.out_dir, "monitor_reference.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    import stim
    with open(os.path.join(a.out_dir, "run_config.json"), "w", newline="\n") as f:
        json.dump(dict(scored_from=SCORED_FROM, seed=200, python=sys.version.split()[0], numpy=np.__version__, stim=stim.__version__,
                       machine=platform.machine()), f, indent=1)
        f.write("\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
