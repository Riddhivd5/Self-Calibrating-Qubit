"""
headline_detector_figure.py  --  drift detector on the Arty A7-100T: readout-vs-physical ROC, and alarms on the real IBM data.

Nothing is re-run. Inputs:
  results/board_attribution/attribution_board.csv     board score of every attribution test window (and .json for the AUCs)
  results/board_loop/real_q{0,1,2}/board_steps.csv    frozen arm: misassignment and monitor alarm at each of 149 snapshots
  results/real149/real_event_checks.csv               per snapshot: readout-error events (real_event_checks.py) and steps at
                                                      which the IBM-reported readout_error of the qubit changed
(a) ROC of the calibrated attribution, positive class = readout drift, readout-error levels 1x and 2x, with all physical
    kinds and without reset errors. (b)-(d) one panel per qubit: misassignment at the frozen boundary on the board, the
    snapshots at which the board's monitor alarmed, the events, and the IBM readout_error changes.

Usage (repo root): python headline_detector_figure.py --out-dir results/detector_figure
Outputs: detector_figure.png, detector_figure.pdf, detector_roc_points.csv, detector_real_alarms.csv, detector_figure.md
"""
import argparse
import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy import stats

BLUE, RED, VIOLET, GREY, INK = "#2a78d6", "#e34948", "#4a3aa7", "#8a8a8a", "#222222"
CURVES = [  # (level, leave out, label, colour, line style, width)
    (1.0, (), "1x, all physical kinds", BLUE, "-", 1.6),
    (2.0, (), "2x, all physical kinds", RED, "--", 1.4),
    (1.0, ("reset",), "1x, without reset errors", VIOLET, ":", 1.8),
    (2.0, ("reset",), "2x, without reset errors", "#eda100", "-.", 1.4),
]


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def roc(score, positive):
    """ROC points over all thresholds (tied scores move together) and the trapezoid area under them."""
    order = np.argsort(-score, kind="stable")
    s, y = score[order], positive[order]
    last = np.r_[s[1:] != s[:-1], True]
    tpr = np.r_[0.0, np.cumsum(y)[last] / y.sum()]
    fpr = np.r_[0.0, np.cumsum(~y)[last] / (~y).sum()]
    return fpr, tpr, float(np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out-dir", default=os.path.join("results", "detector_figure"))
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)

    # ---------------------------------------------------------------- ROC from the board scores
    att = read(os.path.join(a.results, "board_attribution", "attribution_board.csv"))
    stored = json.load(open(os.path.join(a.results, "board_attribution", "attribution_board.json")))["results"]
    curves = []
    for level, out_kinds, label, col, ls, lw in CURVES:
        x = [r for r in att if float(r["base"]) == level and r["kind"] not in out_kinds]
        y = np.array([r["readout_drift"] == "1" for r in x])
        score = np.array([int(r["board_score"]) for r in x], np.int64)
        dec = np.array([r["board_readout"] == "1" for r in x])
        fpr, tpr, auc = roc(score, y)
        name = "without reset" if out_kinds else "all kinds"
        ref = [s for s in stored if s["base"] == level and s["set"] == name][0]
        if abs(auc - ref["auc_board"]) > 1e-9 or (int(y.sum()), int((~y).sum())) != (ref["n_readout"], ref["n_physical"]):
            sys.exit(f"ROC at {level}x ({name}) does not reproduce attribution_board.json: AUC {auc} vs {ref['auc_board']}")
        curves.append(dict(level=level, set=name, label=label, col=col, ls=ls, lw=lw, fpr=fpr, tpr=tpr, auc=auc,
                           n_pos=int(y.sum()), n_neg=int((~y).sum()),
                           op=(float(dec[~y].mean()), float(dec[y].mean()))))

    # ---------------------------------------------------------------- alarms on the real data
    ev = read(os.path.join(a.results, "real149", "real_event_checks.csv"))
    qubits = []
    for q in range(3):
        e = [r for r in ev if r["qubit"] in (str(q), f"q{q}")]
        b = [r for r in read(os.path.join(a.results, "board_loop", f"real_q{q}", "board_steps.csv")) if r["arm"] == "frozen"]
        if len(e) != len(b) or max(abs(float(x["hours"]) - float(y["t"])) for x, y in zip(e, b)) > 0.01:
            sys.exit(f"q{q}: board steps and snapshots do not line up")
        d = dict(t=np.array([float(r["t"]) for r in b]), mis=100 * np.array([float(r["misassign"]) for r in b]),
                 alarm=np.array([r["alarm"] == "1" for r in b]), event=np.array([r["event"] == "1" for r in e]),
                 scored=np.array([r["scored"] == "1" for r in e]), ibm=np.array([r["ibm_readout_error_changed"] == "1" for r in e]),
                 stamp=[r["timestamp_utc"] for r in e])
        qubits.append(d)

    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "pdf.fonttype": 42, "ps.fonttype": 42})
    fig = plt.figure(figsize=(7.16, 4.7))
    left = fig.add_axes([0.072, 0.44, 0.30, 0.30 * 7.16 / 4.7])
    left.plot([0, 1], [0, 1], color="#cccccc", linewidth=0.8)
    for c in curves:
        left.plot(c["fpr"], c["tpr"], color=c["col"], linestyle=c["ls"], linewidth=c["lw"], label=f"{c['label']} (AUC {c['auc']:.3f})")
        left.plot(*c["op"], marker="o", markersize=4, markerfacecolor="white", markeredgecolor=c["col"], linestyle="none")
    left.set_xlim(-0.015, 1.0)
    left.set_ylim(0, 1.025)
    left.set_xlabel("False positive rate (physical called readout)")
    left.set_ylabel("True positive rate (readout drift)")
    left.set_title("(a) Readout vs physical drift, board", loc="left")
    left.legend(loc="upper left", bbox_to_anchor=(-0.14, -0.2), frameon=False, fontsize=7, handlelength=2.8,
                title="Readout-error level; circle: board decision", title_fontsize=7, alignment="left")
    rows = [fig.add_axes([0.46, y0, 0.53, 0.205]) for y0 in (0.668, 0.382, 0.096)]
    for q, (ax, d) in enumerate(zip(rows, qubits)):
        day = d["t"] / 24.0
        top = d["mis"].max() * 1.12
        ax.plot(day, d["mis"], color=GREY, linewidth=0.8, zorder=2)
        ax.axhline(d["mis"][0], color=GREY, linewidth=0.7, linestyle=(0, (4, 3)), zorder=1)
        ax.plot(day[d["alarm"]], d["mis"][d["alarm"]], "o", color=RED, markersize=2.6, linestyle="none", zorder=3)
        ax.plot(day[d["event"]], d["mis"][d["event"]], "o", markersize=6, markerfacecolor="none", markeredgecolor=INK,
                markeredgewidth=0.8, linestyle="none", zorder=4)
        ax.plot(day[d["ibm"]], np.full(d["ibm"].sum(), -0.09 * top), "|", color=BLUE, markersize=5, markeredgewidth=0.9, linestyle="none")
        ax.set_ylim(-0.17 * top, top)
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4, steps=[1, 2, 2.5, 5, 10]))
        ax.set_yticks([v for v in ax.get_yticks() if 0 <= v <= top])
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_xlim(-0.3, 16)
        ax.set_xticks(np.arange(0, 17, 4))
        ax.set_title(f"({'bcd'[q]}) q{q}: {int(d['alarm'].sum())} alarms in {len(day)} snapshots", loc="left")
        if q < 2:
            ax.tick_params(labelbottom=False)
    rows[2].set_xlabel("Days since first snapshot")
    rows[1].set_ylabel("Misassignment at the frozen boundary (%)")
    for ax in [left] + rows:
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    handles = [Line2D([], [], marker="o", color=RED, linestyle="none", markersize=3.5, label="Board alarm"),
               Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=INK, linestyle="none", markersize=6, label="Readout-error event"),
               Line2D([], [], marker="|", color=BLUE, linestyle="none", markersize=7, label="IBM readout_error changed"),
               Line2D([], [], color=GREY, linewidth=0.8, linestyle=(0, (4, 3)), label="Value at first snapshot")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.455, 1.0), ncol=2, frameon=False, fontsize=6.8,
               handletextpad=0.4, columnspacing=0.9)
    fig.savefig(os.path.join(a.out_dir, "detector_figure.png"), dpi=300, metadata={"Software": None})
    fig.savefig(os.path.join(a.out_dir, "detector_figure.pdf"), metadata={"CreationDate": None, "Creator": None, "Producer": None})
    plt.close(fig)

    with open(os.path.join(a.out_dir, "detector_roc_points.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["readout_error_level", "set", "false_positive_rate", "true_positive_rate"])
        for c in curves:
            for x, y in zip(c["fpr"], c["tpr"]):
                w.writerow([c["level"], c["set"], f"{x:.6f}", f"{y:.6f}"])
    with open(os.path.join(a.out_dir, "detector_real_alarms.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["qubit", "snapshot", "timestamp_utc", "hours", "board_misassignment_percent", "board_alarm", "event", "scored",
                    "ibm_readout_error_changed"])
        for q, d in enumerate(qubits):
            for i in range(len(d["t"])):
                w.writerow([f"q{q}", i, d["stamp"][i], f"{d['t'][i]:.3f}", f"{d['mis'][i]:.3f}", int(d["alarm"][i]), int(d["event"][i]),
                            int(d["scored"][i]), int(d["ibm"][i])])

    frac = lambda x: f"{int(x.sum())} / {len(x)} ({100 * x.mean():.0f}%)"
    L = ["# Drift detector on the Arty A7-100T", "",
         "Figure: `detector_figure.png` / `.pdf`, written by `headline_detector_figure.py` from the board files and "
         "`results/real149/real_event_checks.csv`.", "",
         "## (a) Readout-vs-physical attribution (Stim-generated syndromes, scored on the board)", "",
         "| readout-error level | set | readout / physical windows | AUC | board decision: true positive rate | false positive rate |",
         "|---|---|---|---|---|---|"]
    L += [f"| {c['level']:g}x | {c['set']} | {c['n_pos']} / {c['n_neg']} | {c['auc']:.3f} | {c['op'][1]:.3f} | {c['op'][0]:.3f} |" for c in curves]
    L += ["", "## (b)-(d) Alarms on the replayed real data (frozen boundary)", "",
          "Event: misassignment at the boundary frozen at the first snapshot above twice its baseline (labelled IQ points; "
          "baseline from snapshots 1-10, which are not scored). Alarm: the board's monitor, which uses syndromes only and compares "
          "with reference windows taken at the first snapshot.", "",
          "| qubit | alarms, all snapshots | event snapshots alarmed | event onsets alarmed | scored snapshots without event alarmed | "
          "alarmed, misassignment >= 1.3x first value | alarmed, below 1.3x |", "|---|---|---|---|---|---|---|"]
    for q, d in enumerate(qubits):
        high = d["mis"] >= 1.3 * d["mis"][0] - 1e-9
        onset = d["event"] & ~np.r_[False, d["event"][:-1]]
        L.append(f"| q{q} | {frac(d['alarm'])} | {frac(d['alarm'][d['event']])} | {frac(d['alarm'][onset])} | "
                 f"{frac(d['alarm'][d['scored'] & ~d['event']])} | "
                 f"{frac(d['alarm'][high])} | {frac(d['alarm'][~high])} |")
    L += ["", "## Alarms and IBM calibration changes", "",
          "IBM change: the backend's reported readout_error of the qubit differs from the previous snapshot (steps 1-148).", "",
          "| qubit | alarmed at a change | alarmed elsewhere | Fisher exact p |", "|---|---|---|---|"]
    for q, d in enumerate(qubits):
        x, y = d["alarm"][1:][d["ibm"][1:]], d["alarm"][1:][~d["ibm"][1:]]
        p = stats.fisher_exact([[x.sum(), len(x) - x.sum()], [y.sum(), len(y) - y.sum()]]).pvalue
        L.append(f"| q{q} | {frac(x)} | {frac(y)} | {p:.2f} |")
    L += ["", "## To say with the figure", "",
          "- Reset errors cannot be told from readout errors in the syndromes; at 1x they are the only cause of the AUC below 1, at 2x "
          "some decay-drift windows are also missed.",
          "- No association between the alarms and the IBM calibration changes was found on any of the three qubits. Do not claim "
          "that the detector fires on IBM recalibrations.",
          "- On q0 the monitor alarms in most snapshots, mostly outside events: the misassignment stays above its value at the first "
          "snapshot, against which the monitor compares, while the event threshold is set from snapshots 1-10.",
          "- The 1.3x split is a description added afterwards; the monitor's own threshold acts on the syndrome fire rate.",
          "- Events are defined from the same IBM snapshots (labelled points); they are not an independent ground truth. "
          "Neighbouring snapshots are not independent, so the p values are indicative only."]
    with open(os.path.join(a.out_dir, "detector_figure.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
