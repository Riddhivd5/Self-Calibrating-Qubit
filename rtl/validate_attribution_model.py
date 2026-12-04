"""
validate_attribution_model.py -- does the integer attribution of rtl/attribution_model.py keep the software classifier's
performance?

Same experiment as attribution_heldout.py at the board's window (1500 shots): readout drift (symmetric, shift, decay) vs physical
drift (both, data, gate, t1, dephasing, reset), each tuned to a fire-rate rise (drift sizes from
results/attribution_heldout/attribution_heldout.md), trained on symmetric/shift/both at +40/+100/+200%, tested on all nine kinds
at the held-out +30/+60/+150/+250%. For every window the float features (drift_framework.features) and the integer features
(attribution_model.features_int) are computed from the same detection events. The float logistic regression is folded into
integer coefficients; the AUC and accuracy of the integer score are compared with the float classifier on the same test windows.

Writes attribution_fixed_point.md/.json and attribution_config.json (float classifier, healthy per-ancilla rates and the integer
configuration for 1500-shot windows, used by board_host.py) plus attribution_test_windows.npz (a few windows per condition for
the RTL test).
Usage (repo root): python rtl/validate_attribution_model.py --out-dir results/<new folder>   (about 5-10 minutes)
"""
import argparse
import json
import os
import re
import sys
import time

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import attribution_model as am
from attribution_heldout import PHYSICAL, READOUT, TRAIN_KINDS, Source
from drift_framework import features


def read_sizes(path):
    txt = open(path).read()
    head = re.search(r"^\| kind \| (.+) \|$", txt, re.M).group(1).split(" | ")
    levels = [int(x.strip("+%")) / 100 for x in head]
    sizes = {}
    for kind in READOUT + PHYSICAL:
        row = re.search(rf"^\| {kind} \| (.+) \|$", txt, re.M).group(1).split(" | ")
        for lev, v in zip(levels, row):
            sizes[(kind, lev)] = float(v)
    return sizes


def collect(sizes, levels, win, n_win, seed0, lay, ref, pairs, anc, M, keep):
    """{(kind, level): (float features (n_win, 3), integer features (n_win, 3))}; seeds as attribution_heldout.collect."""
    X, kept = {}, {}
    for ki, kind in enumerate(READOUT + PHYSICAL):
        for li, lev in enumerate(levels):
            src = Source(5, 0.001, kind, sizes[(kind, lev)], seed0 + 1000 * ki + 10 * li)
            fl, it = [], []
            for w in range(n_win):
                det = src.window(win)
                f = features(det, lay, ref)
                fl.append([f["fire_rate"], f["tcorr"], f["asym"]])
                it.append(am.features_int(det, M, pairs, anc))
                if w < keep:
                    kept[(kind, lev, w)] = np.packbits(det.astype(np.uint8), axis=1)
            X[(kind, lev)] = (np.array(fl), np.array(it, dtype=object))
    return X, kept


def stack(X, kinds, levels, which):
    xs, ys = [], []
    for (k, l), v in X.items():
        if k in kinds and l in levels:
            xs.append(v[which])
            ys.append(np.full(len(v[which]), int(k in READOUT)))
    return np.concatenate(xs), np.concatenate(ys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--win", type=int, default=1500)
    ap.add_argument("--n-win", type=int, default=150)
    ap.add_argument("--keep", type=int, default=2, help="windows per test condition saved for the RTL test")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    names = ["attribution_fixed_point.md", "attribution_fixed_point.json", "attribution_config.json", "attribution_test_windows.npz"]
    if any(os.path.exists(os.path.join(a.out_dir, n)) for n in names) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    t0 = time.time()
    sizes = read_sizes(os.path.join(os.path.dirname(HERE), "results", "attribution_heldout", "attribution_heldout.md"))
    pairs, anc, _, lay = am.layout()
    healthy = Source(5, 0.001, "healthy", 0.0, 1)
    ref = features(healthy.window(200000), lay, np.ones(lay.n_anc))["per_anc"]
    n_det = np.bincount(anc, minlength=am.N_ANC)
    s = am.choose_s(ref, n_det)
    M = am.ancilla_weights(ref, n_det, s)
    train_lv, test_lv = [0.4, 1.0, 2.0], [0.3, 0.6, 1.5, 2.5]
    print(f"s = {s}, M = {M}", flush=True)
    Xtr, _ = collect(sizes, train_lv, a.win, a.n_win, 10_000 + a.win, lay, ref, pairs, anc, M, 0)
    print(f"training windows done ({time.time() - t0:.0f} s)", flush=True)
    Xte, kept = collect(sizes, test_lv, a.win, a.n_win, 5_000_000 + a.win, lay, ref, pairs, anc, M, a.keep)
    print(f"test windows done ({time.time() - t0:.0f} s)", flush=True)

    Xa, ya = stack(Xtr, TRAIN_KINDS, train_lv, 0)
    sc = StandardScaler().fit(Xa)
    lr = LogisticRegression(max_iter=1000).fit(sc.transform(Xa), ya)
    w, b = lr.coef_[0], float(lr.intercept_[0])
    coef, G = am.quantize_classifier(w, b, sc.mean_, sc.scale_, a.win, s)
    am.check_ranges(a.win, M, coef)

    rows, res = [], {}
    for label, phys in (("all held-out conditions", PHYSICAL), ("without the reset-error kind", tuple(k for k in PHYSICAL if k != "reset"))):
        Xf, y = stack(Xte, READOUT + phys, test_lv, 0)
        Xi, _ = stack(Xte, READOUT + phys, test_lv, 1)
        pf = lr.predict_proba(sc.transform(Xf))[:, 1]
        si = np.array([am.score_int(int(F), int(T), int(R), coef) for F, T, R in Xi], dtype=object)
        sf = np.array([float(x) for x in si])
        auc_f, auc_i = roc_auc_score(y, pf), roc_auc_score(y, sf)
        acc_f, acc_i = float(np.mean((pf >= 0.5) == y)), float(np.mean((si >= 0) == y))
        agree = float(np.mean((pf >= 0.5) == (si >= 0)))
        res[label] = dict(n_readout=int(y.sum()), n_physical=int((1 - y).sum()), auc_float=auc_f, auc_int=auc_i, acc_float=acc_f,
                          acc_int=acc_i, decision_agreement=agree)
        rows.append(f"| {label} | {int(y.sum())} / {int((1 - y).sum())} | {auc_f:.4f} | {auc_i:.4f} | {acc_f:.4f} | {acc_i:.4f} | {agree:.4f} |")
    # integer features vs float features on the test windows
    Xf, _ = stack(Xte, READOUT + PHYSICAL, test_lv, 0)
    Xi, _ = stack(Xte, READOUT + PHYSICAL, test_lv, 1)
    fire_i = np.array([int(F) / (am.DETS * a.win) for F, _, _ in Xi])
    tc_i = np.array([int(T) / (am.N_PAIRS * a.win * a.win) for _, T, _ in Xi])
    as_i = np.array([int(R) / (am.N_ANC * a.win * 2.0 ** s) for _, _, R in Xi])
    err = dict(fire_max_abs=float(np.max(np.abs(fire_i - Xf[:, 0]))), tcorr_max_abs=float(np.max(np.abs(tc_i - Xf[:, 1]))),
               asym_max_rel=float(np.max(np.abs(as_i - Xf[:, 2]) / Xf[:, 2])))

    cfg = dict(win_shots=a.win, s=s, M=M, coef=dict(bias=coef[0], af=coef[1], at=coef[2], ar=coef[3]), scale_log2=G,
               float_classifier=dict(w=w.tolist(), b=b, mean=sc.mean_.tolist(), scale=sc.scale_.tolist()),
               ref_per_ancilla=ref.tolist(), detectors_per_ancilla=n_det.tolist(),
               note="score = bias + af*F + at*T + ar*R >= 0 -> readout drift; see rtl/attribution_model.py")
    json.dump(cfg, open(os.path.join(a.out_dir, "attribution_config.json"), "w"), indent=1)
    json.dump(dict(results=res, feature_errors=err, cmd=" ".join(sys.argv), seconds=round(time.time() - t0)),
              open(os.path.join(a.out_dir, "attribution_fixed_point.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out_dir, "attribution_test_windows.npz"),
                        **{f"{k}_{l}_{w}": v for (k, l, w), v in kept.items()})
    L = ["# Integer attribution (rtl/attribution_model.py) vs the float classifier", "",
         f"Window {a.win} shots, {a.n_win} windows per condition; trained on {', '.join(TRAIN_KINDS)} at +40/+100/+200% fire-rate rise, "
         "tested on all nine kinds at +30/+60/+150/+250% (as attribution_heldout.py; drift sizes from its results). Positive class = "
         "readout drift. Both classifiers see the same detection events.", "",
         "| test set | readout / physical windows | AUC float | AUC integer | accuracy float | accuracy integer | same decision |",
         "|---|---|---|---|---|---|---|", *rows, "",
         f"Integer vs float features on all test windows: fire rate max |error| {err['fire_max_abs']:.2e}, correlation max |error| "
         f"{err['tcorr_max_abs']:.2e}, asymmetry max relative error {err['asym_max_rel']:.2e}.", "",
         f"Configuration: s = {s}, M_k = {M}, coefficients (bias, af, at, ar) = {coef} (scale 2^{G})."]
    open(os.path.join(a.out_dir, "attribution_fixed_point.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
