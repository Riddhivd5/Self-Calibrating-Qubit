"""
periodic_downtime.py  --  periodic labelled recalibration WITH downtime, against label-free adaptation.

The closed loop is ler_comparison.py, unchanged (same data, seeds, physics, decoder and arms). This script only adds more
periodic-recalibration intervals (4, 8, 96 h next to the existing 12, 24, 48 h) and then charges each recalibration a
downtime T_cal, during which the QEC cycle is paused and the qubit does no useful work. The label-free arms
(em_pi_fast_lag = always-on adaptation, gated_v5_lag = detector-gated adaptation, both measured online at the boundary
from before each window's data) never pause.

T_cal is not measured on a device here, so it is swept (1 min, 10 min, 1 h per recalibration). Downtime fraction =
recalibrations x T_cal / run length. For each scenario the summary gives the pooled LER of every arm, and the shortest
periodic interval whose LER is no worse than the gated adaptive arm, with the downtime that interval costs.

Usage (repo root, same requirements as ler_comparison.py):
    python periodic_downtime.py --scenarios step_q1 slow_q1 real_q0 real_q1 real_q2 --seeds 8 --out-dir results/periodic_downtime
Outputs in --out-dir: downtime_windows.csv (every arm, every window), downtime_summary.md, downtime_tradeoff.png,
run_config.json. Existing arms reproduce results/closed_loop/*/ler_windows.csv window for window (same seeds).
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time

import numpy as np

import ler_comparison as lc
import adaptive_boundary_v5 as v5

INTERVALS = (4.0, 8.0, 12.0, 24.0, 48.0, 96.0)          # hours between labelled recalibrations
T_CAL_MIN = (1.0, 10.0, 60.0)                            # downtime per recalibration, minutes (assumed, swept)
ADAPTIVE = ("em_pi_fast_lag", "gated_v5_lag")            # deployable label-free arms, measured online
LABEL = {"frozen": "frozen", "em_pi_fast_lag": "adaptive, always on", "gated_v5_lag": "adaptive, detector-gated"}


def arm_name(h):
    return f"periodic_{h:g}h"


def run_length_h(t):
    """Wall-clock span of a run: first window to last window plus one median window spacing."""
    t = np.asarray(t, float)
    return float(t[-1] - t[0] + (np.median(np.diff(t)) if len(t) > 1 else 0.0))


def pooled(runs, arm):
    k = sum(int(r[arm]["k"].sum()) for r in runs)
    n = sum(len(r[arm]["k"]) for r in runs) * v5.WIN
    return k, n


def summarise(name, cls, runs, rng, boot=2000):
    arms = ["frozen"] + [arm_name(h) for h in INTERVALS] + list(ADAPTIVE)
    span = np.mean([run_length_h(r["_t"]) for r in runs])
    # bootstrap over runs (seeds), as in ler_comparison
    nr = len(runs)
    bs = {m: [] for m in arms}
    for _ in range(boot):
        pick = rng.integers(0, nr, nr)
        for m in arms:
            k = sum(int(runs[i][m]["k"].sum()) for i in pick)
            n = sum(len(runs[i][m]["k"]) for i in pick) * v5.WIN
            bs[m].append(k / n)
    L = [f"## {name}  ({cls})", "",
         f"{nr} runs; run length {span:.1f} h; {len(runs[0]['_t'])} windows x {v5.WIN} shots per run.", "",
         "| arm | recalibrations per run | pooled LER | 95% CI (bootstrap over runs) | "
         + " | ".join(f"downtime at {c:g} min" for c in T_CAL_MIN) + " |",
         "|---|---|---|---|" + "---|" * len(T_CAL_MIN)]
    ler, rec = {}, {}
    for m in arms:
        k, n = pooled(runs, m)
        ler[m] = k / n
        rec[m] = np.mean([r["_recal"][m] for r in runs]) if m.startswith("periodic") else 0.0
        lo, hi = np.percentile(bs[m], [2.5, 97.5])
        dt = " | ".join(f"{100 * rec[m] * c / 60.0 / span:.2f}%" for c in T_CAL_MIN)
        L.append(f"| {LABEL.get(m, m)} | {rec[m]:.1f} | {100 * ler[m]:.3f}% | [{100 * lo:.3f}, {100 * hi:.3f}] | {dt} |")
    L.append("")
    g = "gated_v5_lag"
    match = [h for h in INTERVALS if ler[arm_name(h)] <= ler[g]]
    if match:
        h = max(match)
        m = arm_name(h)
        L.append(f"Longest tested interval with LER no worse than the gated adaptive arm ({100 * ler[g]:.3f}%): every {h:g} h "
                 f"({100 * ler[m]:.3f}%), i.e. {rec[m]:.1f} recalibrations per run = "
                 + ", ".join(f"{100 * rec[m] * c / 60.0 / span:.2f}% downtime at {c:g} min" for c in T_CAL_MIN) + ".")
    else:
        L.append(f"No tested interval (down to {min(INTERVALS):g} h) reaches the gated adaptive arm's LER ({100 * ler[g]:.3f}%).")
    # paired differences, gated minus each periodic interval (negative = adaptive better)
    L.append("")
    L.append("Paired LER difference, gated adaptive minus periodic (percentage points, 95% CI; negative = adaptive better): "
             + "; ".join(f"{h:g} h {100 * (np.mean(bs[g]) - np.mean(bs[arm_name(h)])):+.3f} "
                         f"[{np.percentile(100 * (np.array(bs[g]) - np.array(bs[arm_name(h)])), 2.5):+.3f}, "
                         f"{np.percentile(100 * (np.array(bs[g]) - np.array(bs[arm_name(h)])), 97.5):+.3f}]" for h in INTERVALS) + ".")
    L.append("")
    return "\n".join(L), dict(span=span, ler=ler, rec=rec, ci={m: np.percentile(bs[m], [2.5, 97.5]) for m in arms})


def plot(stats, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = list(stats)
    fig, axs = plt.subplots(1, len(names), figsize=(3.3 * len(names), 3.2), squeeze=False)
    c_mid = T_CAL_MIN[1]
    for ax, name in zip(axs[0], names):
        s = stats[name]
        x = [100 * s["rec"][arm_name(h)] * c_mid / 60.0 / s["span"] for h in INTERVALS]
        y = [100 * s["ler"][arm_name(h)] for h in INTERVALS]
        e = np.array([[100 * (s["ler"][arm_name(h)] - s["ci"][arm_name(h)][0]), 100 * (s["ci"][arm_name(h)][1] - s["ler"][arm_name(h)])] for h in INTERVALS]).T
        ax.errorbar(x, y, yerr=e, fmt="o-", color="#eb6834", ms=4, lw=1.2, capsize=2, label="periodic, labelled")
        for h, xi, yi in zip(INTERVALS, x, y):
            ax.annotate(f"{h:g} h", (xi, yi), textcoords="offset points", xytext=(4, 3), fontsize=7, color="#7a3a10")
        for m, col, mk in (("gated_v5_lag", "#1baf7a", "s"), ("em_pi_fast_lag", "#2a78d6", "^")):
            lo, hi = s["ci"][m]
            ax.errorbar([0], [100 * s["ler"][m]], yerr=[[100 * (s["ler"][m] - lo)], [100 * (hi - s["ler"][m])]], fmt=mk, color=col,
                        ms=6, capsize=2, label=LABEL[m])
        ax.axhline(100 * s["ler"]["frozen"], color="#888", ls="--", lw=1, label="frozen")
        ax.set_title(name, fontsize=9)
        ax.set_xlabel(f"downtime (% of wall-clock, {c_mid:g} min per recalibration)", fontsize=7)
        ax.tick_params(labelsize=7)
        ax.grid(alpha=0.25)
    axs[0][0].set_ylabel("logical error rate (%)", fontsize=8)
    axs[0][0].legend(fontsize=6, loc="best")
    fig.tight_layout()
    fig.savefig(path, dpi=200)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="+", default=["step_q1", "slow_q1", "real_q0", "real_q1", "real_q2"])
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--out-dir", default="results/periodic_downtime")
    ap.add_argument("--force", action="store_true", help="allow overwriting existing outputs in --out-dir")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    outs = ["downtime_windows.csv", "downtime_summary.md", "downtime_tradeoff.png", "run_config.json"]
    clash = [f for f in outs if os.path.exists(os.path.join(a.out_dir, f))]
    if clash and not a.force:
        sys.exit(f"refusing to overwrite {clash} in {a.out_dir}; use a new --out-dir or pass --force")
    # ler_comparison's defaults for everything else (same as the closed_loop runs)
    la = argparse.Namespace(strength=4.0, phys_ramp=3.0, refit_strength=1.0, refit_hours=336.0, refit_step=2.0, shift_sigma=1.0,
                            n_unl=1500, batch_sizes=[100, 300], data_dir="data", d=5, pphys=0.001)
    v5.D, v5.P_PHYS = la.d, la.pphys
    lc.PERIODS = {arm_name(h): h for h in INTERVALS}
    lc.ARMS = [m for m in lc.ARMS if not m.startswith("periodic")] + list(lc.PERIODS)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    json.dump(dict(args=vars(a), ler_comparison_args=vars(la), intervals_h=INTERVALS, t_cal_min=T_CAL_MIN, git_commit=commit,
                   time=time.strftime("%Y-%m-%d %H:%M:%S"), cmd=" ".join(sys.argv)),
              open(os.path.join(a.out_dir, "run_config.json"), "w"), indent=1)
    etas = lc.read_etas()
    rng = np.random.default_rng(1)
    cache = {}
    hws = lambda pp: cache.setdefault(round(pp, 5), lc.HW(pp))
    hw0 = hws(v5.P_PHYS)
    S = lc.scenarios(la)
    rows, md, stats = [], ["# Periodic labelled recalibration with downtime vs label-free adaptation", "",
                           "Downtime per recalibration (T_cal) is assumed, not measured; it is swept. The QEC cycle is paused during "
                           "recalibration; the label-free arms never pause. LER is per QEC shot (d = 5, physical error 0.001), pooled over "
                           "runs and windows; adaptive arms are measured online (boundary from before each window's data).", ""], {}
    for name in a.scenarios:
        cfg = S[name]
        runs = []
        for k in range(a.seeds):
            seed = lc.TEST0 + k
            data = lc.build_data(cfg, seed, k, la)
            r = lc.run(data, cfg["p1"], hw0, hws, lc.design_matcher(data), etas, cfg["phys"], seed)
            runs.append(r)
            for m in ["frozen"] + list(lc.PERIODS) + list(ADAPTIVE):
                for i in range(len(r["_t"])):
                    rows.append(dict(scenario=name, run=k, arm=m, step=i, t=r["_t"][i], errors=int(r[m]["k"][i]), shots=v5.WIN,
                                     misassign=r[m]["p"][i], recal_per_run=r["_recal"].get(m, 0)))
            print(f"  {name} run {k + 1}/{a.seeds} done", flush=True)
        text, stats[name] = summarise(name, lc.scenario_class(name, cfg, la), runs, rng)
        print(text, flush=True)
        md.append(text)
    with open(os.path.join(a.out_dir, "downtime_windows.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    open(os.path.join(a.out_dir, "downtime_summary.md"), "w").write("\n".join(md) + "\n")
    plot(stats, os.path.join(a.out_dir, "downtime_tradeoff.png"))


if __name__ == "__main__":
    main()
