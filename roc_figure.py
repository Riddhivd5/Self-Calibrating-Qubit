"""roc_figure.py -- single-column ROC figure for readout-vs-physical attribution, from the curve points that
attribution_heldout.py --roc-points writes (attribution_heldout_roc_points.csv). Nothing is recomputed: each AUC in the legend is
the area under the stored curve (trapezoid rule on the ROC points, which equals sklearn's roc_auc_score for the same scores).

Usage (repo root): python roc_figure.py results/attribution_heldout [--window 250]
Writes <folder>/roc_figure_w<window>.pdf and .png.
"""
import argparse
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

STYLE = {"all kinds": dict(color="#1f4e8c", lw=1.8, label="all physical kinds"),
         "all but reset": dict(color="#2a9d8f", lw=1.4, ls=(0, (5, 2)), label="all except reset errors"),
         "vs reset": dict(color="#c0392b", lw=1.2, ls=(0, (1, 1.5)), label="reset errors only")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--window", type=int, default=250)
    a = ap.parse_args()
    curves = defaultdict(lambda: ([], []))
    for r in csv.DictReader(open(os.path.join(a.folder, "attribution_heldout_roc_points.csv"))):
        if int(r["window"]) == a.window:
            curves[r["curve"]][0].append(float(r["fpr"]))
            curves[r["curve"]][1].append(float(r["tpr"]))
    plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.linewidth": 0.6})
    fig, ax = plt.subplots(figsize=(3.4, 3.1))
    ax.plot([0, 1], [0, 1], color="0.75", lw=0.7)
    aucs = {}
    for name, st in STYLE.items():
        x, y = map(np.array, curves[name])
        aucs[name] = float(np.trapezoid(y, x))
        kw = dict(st); kw["label"] = f"{st['label']} (AUC {aucs[name]:.2f})"
        ax.plot(x, y, **kw)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.01)
    ax.set_xlabel("false positive rate (physical drift called readout)")
    ax.set_ylabel("true positive rate")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), fontsize=7, frameon=False,
              title=f"readout vs physical drift, {a.window}-shot windows", title_fontsize=7)
    fig.tight_layout()
    base = os.path.join(a.folder, f"roc_figure_w{a.window}")
    fig.savefig(base + ".pdf"); fig.savefig(base + ".png", dpi=300)
    print(f"wrote {base}.pdf and .png; AUCs: " + ", ".join(f"{k} {v:.3f}" for k, v in aucs.items()))


if __name__ == "__main__":
    main()
