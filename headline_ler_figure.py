"""
headline_ler_figure.py  --  logical error rate against wall-clock time under drift, from the Arty A7-100T runs.

Reads results/board_loop/<run>/board_steps.csv (arms frozen, periodic_24h, fast, gated). No simulation is re-run.
  top row     simulated drift, step_q1 and slow_q1: the three seeds pooled window by window (a window every 4 h,
              3 x 1500 shots per point), logarithmic axis
  bottom row  replayed real IBM drift, real_q0, real_q1, real_q2 (seed 200): 149 snapshots with uneven spacing, pooled
              in 24 h bins from the first snapshot (point placed at the mean snapshot time of the bin), linear axis
Shaded: 95 % Wilson interval of the frozen and gated arms. The step of step_q1 is applied at 56 h.
periodic_24h is a labelled recalibration every 24 h; its downtime does not appear in the logical error rate (see
results/periodic_downtime).

Usage (repo root): python headline_ler_figure.py --out-dir results/ler_over_time
Outputs: ler_over_time.png, ler_over_time.pdf, ler_over_time.csv (every plotted point), ler_over_time.md (totals)
"""
import argparse
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ler_comparison import wilson

SIM = [("step_q1", "Simulated step drift"), ("slow_q1", "Simulated slow drift")]
REAL = [("real_q0", "Replayed real drift, q0"), ("real_q1", "Replayed real drift, q1"), ("real_q2", "Replayed real drift, q2")]
SEEDS = ("", "_seed1", "_seed2")
BIN_H = 24.0
STEP_ONSET_H = 56.0
# arm: label, colour, line style, marker
STYLE = {"frozen": ("Frozen", "#e34948", "-", "o"),
         "periodic_24h": ("Periodic recalibration (24 h)", "#eda100", "--", "s"),
         "fast": ("Adaptive, always fast", "#4a3aa7", ":", "^"),
         "gated": ("Adaptive, alarm-gated", "#2a78d6", "-", "D")}
BANDS = ("frozen", "gated")


def load(base, run):
    with open(os.path.join(base, run, "board_steps.csv")) as f:
        rows = list(csv.DictReader(f))
    out = {}
    for arm in STYLE:
        x = sorted((int(r["step"]), float(r["t"]), int(r["errors"]), int(r["shots"])) for r in rows if r["arm"] == arm)
        if not x:
            sys.exit(f"{run}: no rows for arm {arm}")
        out[arm] = x
    return out


def pooled_seeds(base, name):
    runs = [load(base, name + s) for s in SEEDS]
    out = {}
    for arm in STYLE:
        pts = []
        for w in zip(*(r[arm] for r in runs)):
            if len({(s, t) for s, t, _, _ in w}) != 1:
                sys.exit(f"{name}: the seeds do not share their window times")
            pts.append((w[0][1], sum(k for _, _, k, _ in w), sum(n for _, _, _, n in w), len(w)))
        out[arm] = pts
    return out


def time_bins(base, name):
    run = load(base, name)
    out = {}
    for arm in STYLE:
        bins = {}
        for _, t, k, n in run[arm]:
            bins.setdefault(int(t // BIN_H), []).append((t, k, n))
        out[arm] = [(float(np.mean([t for t, _, _ in v])), sum(k for _, k, _ in v), sum(n for _, _, n in v), len(v))
                    for _, v in sorted(bins.items())]
    return out


def draw(ax, data, unit):
    for arm in ("frozen", "periodic_24h", "gated", "fast"):
        label, col, ls, mk = STYLE[arm]
        t = np.array([p[0] for p in data[arm]]) / unit
        k, n = np.array([p[1] for p in data[arm]]), np.array([p[2] for p in data[arm]])
        y = 100.0 * k / n
        if arm in BANDS:
            ci = 100.0 * np.array([wilson(int(a), int(b)) for a, b in zip(k, n)])
            ax.fill_between(t, ci[:, 0], ci[:, 1], color=col, alpha=0.13, linewidth=0)
        every = max(1, len(t) // 14)
        ax.plot(t, y, color=col, linestyle=ls, linewidth=1.3, marker=mk, markersize=3.2, markevery=(list(STYLE).index(arm) % every, every),
                label=label, zorder={"frozen": 2, "periodic_24h": 3, "gated": 4, "fast": 5}[arm])
    ax.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join("results", "board_loop"))
    ap.add_argument("--out-dir", default=os.path.join("results", "ler_over_time"))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    data = {n: pooled_seeds(a.dir, n) for n, _ in SIM}
    data.update({n: time_bins(a.dir, n) for n, _ in REAL})

    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "pdf.fonttype": 42, "ps.fonttype": 42})
    fig = plt.figure(figsize=(7.16, 4.9))
    gs = fig.add_gridspec(2, 6, left=0.075, right=0.99, bottom=0.095, top=0.875, hspace=0.52, wspace=1.5)
    top = [fig.add_subplot(gs[0, 0:3]), fig.add_subplot(gs[0, 3:6])]
    bot = [fig.add_subplot(gs[1, 0:2]), fig.add_subplot(gs[1, 2:4]), fig.add_subplot(gs[1, 4:6])]
    plain = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}")
    zeros = [(nm, arm, t) for nm, _ in SIM for arm in STYLE for t, k, _, _ in data[nm][arm] if k == 0]
    if zeros:
        sys.exit(f"windows without logical errors cannot be shown on the logarithmic axis: {zeros}")
    for i, (ax, (name, title)) in enumerate(zip(top, SIM)):
        draw(ax, data[name], 1.0)
        ax.set_yscale("log")
        ax.set_ylim(0.07, 12)
        ax.yaxis.set_major_formatter(plain)
        ax.set_title(f"({'ab'[i]}) {title}", loc="left")
        ax.set_xlabel("Wall-clock time (h)")
        ax.set_xticks(np.arange(0, 169, 24))
    top[0].axvline(STEP_ONSET_H, color="#555555", linewidth=0.8, linestyle=(0, (2, 2)))
    top[0].text(STEP_ONSET_H - 2, 8.5, "step at 56 h", ha="right", va="center", fontsize=7, color="#555555")
    for i, (ax, (name, title)) in enumerate(zip(bot, REAL)):
        draw(ax, data[name], 24.0)
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(plain)
        ax.set_title(f"({'cde'[i]}) {title}", loc="left")
        ax.set_xlabel("Days since first snapshot")
        ax.set_xticks(np.arange(0, 17, 4))
    top[0].set_ylabel("Logical error rate (%)")
    bot[0].set_ylabel("Logical error rate (%)")
    h = dict(zip(*reversed(top[0].get_legend_handles_labels())))
    fig.legend([h[v[0]] for v in STYLE.values()], [v[0] for v in STYLE.values()], loc="upper center", ncol=4, frameon=False,
               fontsize=7.5, handlelength=2.6, columnspacing=1.4)
    fig.savefig(os.path.join(a.out_dir, "ler_over_time.png"), dpi=300, metadata={"Software": None})
    fig.savefig(os.path.join(a.out_dir, "ler_over_time.pdf"), metadata={"CreationDate": None, "Creator": None, "Producer": None})
    plt.close(fig)

    with open(os.path.join(a.out_dir, "ler_over_time.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["panel", "arm", "time_h", "errors", "shots", "ler_percent", "ci_low_percent", "ci_high_percent", "windows_pooled"])
        for name, _ in SIM + REAL:
            for arm in STYLE:
                for t, k, n, m in data[name][arm]:
                    lo_, hi_ = wilson(k, n)
                    w.writerow([name, arm, f"{t:.4f}", k, n, f"{100 * k / n:.5f}", f"{100 * lo_:.5f}", f"{100 * hi_:.5f}", m])

    L = ["# Logical error rate against wall-clock time (Arty A7-100T runs)", "",
         "Figure: `ler_over_time.png` / `.pdf`, written by `headline_ler_figure.py` from `results/board_loop/`. d = 5, physical error "
         "0.001, 1500 shots per window. Panels (a), (b): seeds 200-202 pooled per window. Panels (c)-(e): replayed real IBM drift, "
         "seed 200, 24 h bins. Shaded: 95% Wilson intervals of the frozen and gated arms.", "",
         "## Totals over each whole run", "", "| panel | arm | errors / shots | LER (%) [95% CI] |", "|---|---|---|---|"]
    for name, _ in SIM + REAL:
        for arm in STYLE:
            k, n = sum(p[1] for p in data[name][arm]), sum(p[2] for p in data[name][arm])
            lo_, hi_ = wilson(k, n)
            L.append(f"| {name} | {arm} | {k:,} / {n:,} | {100 * k / n:.3f} [{100 * lo_:.3f}, {100 * hi_:.3f}] |")
    L += ["", "## To say with the figure", "",
          "- The periodic arm needs labelled shots and stops the computation while it recalibrates; that downtime is not part of the "
          "logical error rate shown (see `results/periodic_downtime/`).",
          "- The fast and gated arms nearly coincide.",
          "- In (c)-(e) the intervals of the frozen and gated arms overlap in many bins, and each panel has its own vertical scale.",
          "- Wall-clock time is the time of the drift scenario or of the recorded snapshots, not the duration of the board run."]
    with open(os.path.join(a.out_dir, "ler_over_time.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
