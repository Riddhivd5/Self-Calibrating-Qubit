"""
attribution_feature_check.py  --  does the per-ancilla asymmetry feature add to the two features the attribution RTL uses?

The attribution block (rtl/attribution.v) scores the rise in fire rate and the rise in round-to-round correlation over its
reference windows. The held-out ablation in results/attribution_heldout/ has no row for exactly that pair, so this script
repeats the same protocol (same conditions, tuning, seeds and train / test split as attribution_heldout.py, 1500-shot
windows) and compares

    fire rate + correlation          (the RTL's features)
    fire rate + correlation + asymmetry   (all three)
    correlation + asymmetry, correlation only, for reference

on all held-out conditions pooled and without the reset-error kind. The AUC difference (all three minus the RTL's pair) is
given with a paired 95% bootstrap interval over test windows.

Usage (repo root; about 5 minutes): python attribution_feature_check.py [--out-dir results/attribution_features]
Stim samples differ between computers, so verify.py does not rerun this; check_claims.py reads the saved result.
"""
import argparse
import json
import os
import time

import numpy as np
import stim
from sklearn.metrics import roc_auc_score

import attribution_heldout as ah
from drift_framework import Layout, features

SETS = (("correlation only", [1]), ("fire rate + correlation (RTL features)", [0, 1]), ("correlation + asymmetry", [1, 2]),
        ("all three", [0, 1, 2]))


def paired_boot(y, s_a, s_b, rng, boot):
    i1, i0 = np.where(y == 1)[0], np.where(y == 0)[0]
    d = []
    for _ in range(boot):
        ix = np.r_[rng.choice(i1, len(i1)), rng.choice(i0, len(i0))]
        d.append(roc_auc_score(y[ix], s_a[ix]) - roc_auc_score(y[ix], s_b[ix]))
    return np.percentile(d, [2.5, 97.5])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "attribution_features"))
    ap.add_argument("--window", type=int, default=1500)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    d, pp, win, n_win = 5, 0.001, a.window, 150
    train_levels, test_levels = [0.4, 1.0, 2.0], [0.3, 0.6, 1.5, 2.5]
    rng = np.random.default_rng(0)
    healthy = ah.Source(d, pp, "healthy", 0.0, 1)
    lay = Layout(healthy.circ)
    ref = features(healthy.window(200000), lay, np.ones(lay.n_anc))["per_anc"]
    f0 = healthy.window(200000).mean()
    levels = sorted(set(train_levels) | set(test_levels))
    sizes = {(k, l): ah.tune(d, pp, k, f0 * (1 + l), 60000, 13) for k in ah.READOUT + ah.PHYSICAL for l in levels}
    Xtr = ah.collect(d, pp, lay, ref, sizes, train_levels, win, n_win, 10_000 + win)
    Xte = ah.collect(d, pp, lay, ref, sizes, test_levels, win, n_win, 5_000_000 + win)
    Xa, ya = ah.stack(Xtr, ah.TRAIN_KINDS, train_levels)
    models = {n: ah.fit(Xa, ya, cols) for n, cols in SETS}
    out = dict(window=win, d=d, pphys=pp, stim=stim.__version__, results={})
    L = ["# Does per-ancilla asymmetry add to the attribution features of the RTL?", "",
         f"Protocol of `attribution_heldout.py` (d = {d}, physical error {pp}, {win}-shot windows, {n_win} windows per condition, trained on "
         f"{', '.join(ah.TRAIN_KINDS)} at +40/+100/+200% fire-rate rise, tested on held-out levels +30/+60/+150/+250% and on kinds never seen). "
         "AUC with 95% bootstrap interval over test windows; the difference is a paired bootstrap.", ""]
    for pool, phys in (("all held-out conditions pooled", ah.PHYSICAL), ("without the reset-error kind", tuple(p for p in ah.PHYSICAL if p != "reset"))):
        Xb, yb = ah.stack(Xte, ah.READOUT + phys, test_levels)
        sc = {n: models[n](Xb) for n, _ in SETS}
        L += [f"## {pool} ({int(yb.sum())} readout, {int((1 - yb).sum())} physical windows)", "", "| features | AUC [95% CI] |", "|---|---|"]
        res = {}
        for n, _ in SETS:
            auc, lo, hi = ah.auc_ci(yb, sc[n], rng, a.boot)
            res[n] = dict(auc=auc, lo=lo, hi=hi)
            L.append(f"| {n} | {auc:.3f} [{lo:.3f}, {hi:.3f}] |")
        dl, dh = paired_boot(yb, sc["all three"], sc["fire rate + correlation (RTL features)"], rng, a.boot)
        diff = res["all three"]["auc"] - res["fire rate + correlation (RTL features)"]["auc"]
        res["difference"] = dict(all_three_minus_rtl=diff, lo=float(dl), hi=float(dh))
        L += ["", f"All three minus the RTL's pair: {diff:+.3f} [{dl:+.3f}, {dh:+.3f}]", ""]
        out["results"][pool] = res
    worst = max(abs(r["difference"]["all_three_minus_rtl"]) for r in out["results"].values())
    out["largest_abs_difference"] = worst
    L.append(f"Largest absolute AUC difference between all three features and the RTL's pair, over the two pools: {worst:.4f}.")
    os.makedirs(a.out_dir, exist_ok=True)
    out["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(a.out_dir, "attribution_features.json"), "w", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    with open(os.path.join(a.out_dir, "attribution_features.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
