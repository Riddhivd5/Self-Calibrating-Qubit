"""
validate_attribution_model.py -- trains and checks the calibrated integer attribution of rtl/attribution_model.py.

The features are the rises in fire rate and in round-to-round correlation over the mean of 6 reference windows recorded at the
start (as the drift monitor's reference), so the classifier does not depend on the device's readout-error level.

  training   readout drift (symmetric, shift) vs physical drift (both), at +40/+100/+200% fire-rate rise (drift sizes of
             results/attribution_heldout), at three readout-error levels: 0.5x, 1x and 2x the healthy e0 = 1%, e1 = 2%
  held-out   all nine kinds (also decay, data, gate, t1, dephasing, reset) at +30/+60/+150/+250%, at 0.5x, 1x, 1.5x, 2x and 3x;
             the integer score (bit-exact with the RTL) is compared with the float classifier on the same windows
  closed loop  the frozen-boundary closed loop of ler_comparison.py (controlled step/slow/quiet, physical-error ramp, real
             replay): which alarmed windows does the attribution call readout?

Writes attribution_fixed_point.md/.json, attribution_config.json (float classifier and integer coefficients for 1500-shot
windows, used by board_host.py and validate_board.py) and attribution_test_windows.npz (windows for the RTL test).
Usage (repo root): python rtl/validate_attribution_model.py --out-dir results/<new folder>   (about 10 minutes)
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
import attribution_heldout as ah
import attribution_model as am
from attribution_heldout import PHYSICAL, READOUT, TRAIN_KINDS, circuit

TRAIN_BASES, TEST_BASES = (0.5, 1.0, 2.0), (0.5, 1.0, 1.5, 2.0, 3.0)
TRAIN_LEVELS, TEST_LEVELS = (0.4, 1.0, 2.0), (0.3, 0.6, 1.5, 2.5)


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


class Src:
    """Drift condition at a readout-error level `base` (multiplier on the healthy e0, e1 of attribution_heldout)."""

    def __init__(self, kind, x, seed, base):
        self.circ = circuit(5, 0.001, kind, x) if kind in PHYSICAL else circuit(5, 0.001)
        e0, e1 = ah.E0 * base, ah.E1 * base
        if kind == "symmetric":
            e0, e1 = e0 * x, e1 * x
        elif kind == "shift":
            e0, e1 = e0 + x, e1 * 0.5
        elif kind == "decay":
            e1 = e1 + x
        self.e0, self.e1 = e0, e1
        self.smp = self.circ.compile_sampler(seed=seed)
        self.m2d = self.circ.compile_m2d_converter()
        self.rng = np.random.default_rng(seed + 1)

    def window(self, n):
        out = self.smp.sample(n)
        u = self.rng.random(out.shape)
        flip = np.where(out, u < self.e1, u < self.e0)
        return self.m2d.convert(measurements=out ^ flip, separate_observables=False)


def collect(sizes, bases, levels, kinds, win, n_win, seed0, pairs, keep=0):
    """rows of dict(kind, base, level, y, F, T, dF6, dT6); reference = 6 healthy windows at each base."""
    rows, kept = [], {}
    for bi, base in enumerate(bases):
        h = Src("healthy", 0.0, seed0 + 999_000 + bi, base)
        ref_w = [h.window(win) for _ in range(am.K_REF)]
        ref = [am.features_int(w, pairs) for w in ref_w]
        Fs, Ts = sum(r[0] for r in ref), sum(r[1] for r in ref)
        if keep:
            kept[f"b{base}_ref"] = np.packbits(np.concatenate(ref_w).astype(np.uint8), axis=1)
        for ki, kind in enumerate(READOUT + PHYSICAL):
            if kind not in kinds:
                continue
            for li, lev in enumerate(levels):
                s = Src(kind, sizes[(kind, lev)], seed0 + 100_000 * bi + 1000 * ki + 10 * li, base)
                for j in range(n_win):
                    det = s.window(win)
                    F, T = am.features_int(det, pairs)
                    rows.append(dict(kind=kind, base=base, level=lev, y=int(kind in READOUT), F=F, T=T,
                                     dF6=am.K_REF * F - Fs, dT6=am.K_REF * T - Ts))
                    if j < keep:
                        kept[f"b{base}_{kind}_{lev}_{j}"] = np.packbits(det.astype(np.uint8), axis=1)
    return rows, kept


def closed_loop(lr, sc, coef, win, pairs):
    """Frozen-boundary closed loop (as ler_comparison.py): alarms from detector_model, attribution from the integer model."""
    import adaptive_boundary_v5 as v5
    import detector_model as dt
    import ler_comparison as lc
    sa = argparse.Namespace(data_dir=os.path.join(os.path.dirname(HERE), "data"), n_unl=1500, shift_sigma=1.0, refit_strength=1.0,
                            refit_hours=336.0, refit_step=2.0, phys_ramp=3.0, strength=4.0, batch_sizes=[])
    S = lc.scenarios(sa)
    out = []
    for name in ("quiet_q1", "step_q1", "slow_q1", "physical_quiet_q1", "step_physical_q1", "real_q0", "real_q1", "real_q2"):
        cfg, seed = S[name], lc.TEST0
        d = lc.build_data(cfg, seed, 0, sa)
        n = len(d["steps"])
        cache = {}
        hws = lambda pp: cache.setdefault(round(pp, 6), lc.HW(pp))
        hw0 = hws(v5.P_PHYS)
        smp, rng = hw0.circ.compile_sampler(seed=40_000 + seed), np.random.default_rng(40_000 + seed)
        s0 = d["steps"][0]
        att, mon = am.Attribution(coef), dt.Detector(win * am.DETS)
        for _ in range(am.K_REF):
            F, T = am.features_int(hw0.syndromes(smp, s0["pool0"], s0["pool1"], d["f0"], d["f1"], rng), pairs)
            att.window(F, T)
            mon.window(F)
        rows = []
        for si, sd in enumerate(d["steps"]):
            hw = hws(cfg["phys"](si, n))
            base = 90_000 + 1000 * seed + si
            det = hw.syndromes(hw.circ.compile_sampler(seed=base), sd["pool0"], sd["pool1"], d["f0"], d["f1"], np.random.default_rng(base))
            F, T = am.features_int(det, pairs)
            a, r = mon.window(F), att.window(F, T)
            rows.append((bool(a), r["readout"]))
        al = [x for x in rows if x[0]]
        out.append(dict(scenario=name, windows=n, alarmed=len(al), alarmed_readout=sum(x[1] for x in al),
                        quiet_readout=sum(x[1] for x in rows if not x[0])))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--win", type=int, default=1500)
    ap.add_argument("--n-train", type=int, default=40)
    ap.add_argument("--n-test", type=int, default=30)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    names = ["attribution_fixed_point.md", "attribution_fixed_point.json", "attribution_config.json", "attribution_test_windows.npz"]
    if any(os.path.exists(os.path.join(a.out_dir, n)) for n in names) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    t0 = time.time()
    sizes = read_sizes(os.path.join(os.path.dirname(HERE), "results", "attribution_heldout", "attribution_heldout.md"))
    pairs, _, _, _ = am.layout()
    tr, _ = collect(sizes, TRAIN_BASES, TRAIN_LEVELS, TRAIN_KINDS, a.win, a.n_train, 10_000 + a.win, pairs)
    te, kept = collect(sizes, TEST_BASES, TEST_LEVELS, READOUT + PHYSICAL, a.win, a.n_test, 5_000_000 + a.win, pairs, keep=1)
    print(f"windows done ({time.time() - t0:.0f} s)", flush=True)
    X = lambda rows: np.array([am.float_features(r["dF6"], r["dT6"], a.win) for r in rows])
    sc = StandardScaler().fit(X(tr))
    lr = LogisticRegression(max_iter=2000).fit(sc.transform(X(tr)), [r["y"] for r in tr])
    w, b = lr.coef_[0], float(lr.intercept_[0])
    coef, G = am.quantize_classifier(w, b, sc.mean_, sc.scale_, a.win)
    am.check_ranges(a.win, coef)
    bias, af, at = coef

    res, rows_md = [], []
    for base in TEST_BASES:
        for label, excl in (("all kinds", False), ("without reset", True)):
            sub = [r for r in te if r["base"] == base and not (excl and r["kind"] == "reset")]
            y = np.array([r["y"] for r in sub])
            pf = lr.predict_proba(sc.transform(X(sub)))[:, 1]
            si = np.array([float(bias + af * r["dF6"] + at * r["dT6"]) for r in sub])
            di = np.array([int(bias + af * r["dF6"] + at * r["dT6"] >= 0) for r in sub])
            q = dict(base=base, set=label, n_readout=int(y.sum()), n_physical=int((1 - y).sum()), auc_float=roc_auc_score(y, pf),
                     auc_int=roc_auc_score(y, si), acc_float=float(np.mean((pf >= 0.5) == y)), acc_int=float(np.mean(di == y)),
                     agreement=float(np.mean(di == (pf >= 0.5))))
            res.append(q)
            rows_md.append(f"| {base}x | {label} | {q['n_readout']} / {q['n_physical']} | {q['auc_float']:.4f} | {q['auc_int']:.4f} | "
                           f"{q['acc_float']:.4f} | {q['acc_int']:.4f} | {q['agreement']:.4f} |")
    loop = closed_loop(lr, sc, coef, a.win, pairs)
    print(f"closed loop done ({time.time() - t0:.0f} s)", flush=True)

    cfg = dict(win_shots=a.win, k_ref=am.K_REF, coef=dict(bias=bias, af=af, at=at), scale_log2=G,
               float_classifier=dict(w=w.tolist(), b=b, mean=sc.mean_.tolist(), scale=sc.scale_.tolist()),
               features="x1 = dF/(720 N) (fire-rate rise), x2 = dT/(576 N^2) (correlation rise), over the mean of 6 reference windows",
               training=dict(kinds=list(TRAIN_KINDS), levels=list(TRAIN_LEVELS), readout_levels=list(TRAIN_BASES)),
               note="score = bias + af*dF + at*dT >= 0 -> readout drift; see rtl/attribution_model.py")
    json.dump(cfg, open(os.path.join(a.out_dir, "attribution_config.json"), "w"), indent=1)
    json.dump(dict(heldout=res, closed_loop=loop, cmd=" ".join(sys.argv), seconds=round(time.time() - t0)),
              open(os.path.join(a.out_dir, "attribution_fixed_point.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(a.out_dir, "attribution_test_windows.npz"), **kept)
    L = ["# Calibrated integer attribution (rtl/attribution_model.py)", "",
         "Features: rise in fire rate and in round-to-round correlation over the mean of the 6 reference windows recorded at the start. "
         f"Window {a.win} shots. Trained on {', '.join(TRAIN_KINDS)} at +40/+100/+200% fire-rate rise at readout-error levels "
         f"{', '.join(f'{x}x' for x in TRAIN_BASES)} of e0 = 1%, e1 = 2% ({a.n_train} windows per condition); tested on all nine kinds at "
         f"+30/+60/+150/+250% at {', '.join(f'{x}x' for x in TEST_BASES)} ({a.n_test} windows per condition). Positive class = readout drift. "
         "The integer score is the one the RTL computes.", "",
         "| readout-error level | test set | readout / physical windows | AUC float | AUC integer | accuracy float | accuracy integer | same decision |",
         "|---|---|---|---|---|---|---|---|", *rows_md, "",
         "## Closed loop (frozen boundary, as ler_comparison.py; alarm from the drift monitor model)", "",
         "| scenario | windows | alarmed | alarmed windows called readout | windows without alarm called readout |", "|---|---|---|---|---|"]
    for q in loop:
        L.append(f"| {q['scenario']} | {q['windows']} | {q['alarmed']} | {q['alarmed_readout']} | {q['quiet_readout']} |")
    L += ["", "quiet_q1: no drift; step_q1/slow_q1: readout drift; physical_quiet_q1: physical-error ramp only; step_physical_q1: readout "
          "step and physical ramp together; real_q*: replayed IBM snapshots.", "",
          f"Integer coefficients for {a.win}-shot windows: bias = {bias}, af = {af}, at = {at} (scale 2^{G})."]
    open(os.path.join(a.out_dir, "attribution_fixed_point.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
