"""
validate_recentre.py -- compare the fixed-point boundary update (rtl/recentre_model.py) with the float EM+pi update of
adaptive_boundary_v5.em_step, step by step on the same unlabelled IQ points.

  real       the 149 IBM snapshots, q0-q2, eta 0.3 and 0.9; each update uses 1500 points drawn from the snapshot (30% |1>),
             evaluated on all 2000 labelled points of that snapshot
  simulated  adaptive_boundary_v5.make_data (q0-q2, drift strength 4, seeds 200-201, |1> share 0.5 and 0.1), eta 0.3; generator
             units divided by 4 so the IQ points fit Q1.15
Reports the largest centroid difference (in cloud standard deviations) and the misassignment of each boundary, plus the largest
logit coefficient and multiply-add magnitude seen (the widths the RTL needs).

Usage (repo root):  python rtl/validate_recentre.py --out-dir results/<new folder>
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import recentre_model as rm
from adaptive_boundary import classify, misassign
from adaptive_boundary_v5 import em_step, make_data
from iq_fixedpoint import SCALE, quantize

RANGES = dict(coef=0, acc=0)


def track(I, Q, cx, inv, L):
    a, b, g = rm.logit_coefs(*cx, inv, L)
    RANGES["coef"] = max(RANGES["coef"], abs(a), abs(b), abs(g))
    acc = np.abs(I.astype(np.int64) * a + Q.astype(np.int64) * b + (g << rm.FRAC_IQ)).max()
    RANGES["acc"] = max(RANGES["acc"], int(acc))


def run(steps, f0, f1, sig2, pi, eta):
    """steps: list of (unlabelled points, eval points, eval labels) in normalised units."""
    sig = np.sqrt(sig2)
    inv, L = rm.constants(sig2, pi)
    E = rm.eta_q16(eta)
    cf = [f0, f1]
    cx = (rm.centroid_to_fix(f0), rm.centroid_to_fix(f1))
    dmax, mf, mx, mz = 0.0, [], [], []
    for pts, ev, st in steps:
        n0, n1 = em_step(pts, cf[0], cf[1], pi, sig2)
        cf = [(1 - eta) * cf[0] + eta * n0, (1 - eta) * cf[1] + eta * n1]
        I, Q = quantize(pts.real), quantize(pts.imag)
        track(I, Q, cx, inv, L)
        cx = rm.update(I, Q, cx[0], cx[1], inv, L, E)
        fx = [rm.centroid_to_float(c) for c in cx]
        dmax = max(dmax, abs(fx[0] - cf[0]) / sig, abs(fx[1] - cf[1]) / sig)
        mf.append(misassign(ev, st, *cf)); mx.append(misassign(ev, st, *fx)); mz.append(misassign(ev, st, f0, f1))
    mf, mx, mz = map(np.array, (mf, mx, mz))
    return dict(steps=len(steps), max_centroid_diff_sigma=float(dmax), misassign_frozen=float(mz.mean()),
                misassign_float=float(mf.mean()), misassign_fixed=float(mx.mean()), max_step_misassign_diff=float(np.abs(mf - mx).max()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out_md, out_js = os.path.join(a.out_dir, "recentre_model_check.md"), os.path.join(a.out_dir, "recentre_model_check.json")
    if (os.path.exists(out_md) or os.path.exists(out_js)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    rows = []
    files = sorted(glob.glob(os.path.join(a.data_dir, "iq_*.npz")))
    for q in (0, 1, 2):
        snaps = [np.load(f) for f in files]
        a0, a1 = snaps[0][f"q{q}_state0"] / SCALE, snaps[0][f"q{q}_state1"] / SCALE
        f0, f1 = a0.mean(), a1.mean()
        sig2 = 0.5 * np.mean(np.r_[np.abs(a0 - f0) ** 2, np.abs(a1 - f1) ** 2])
        for eta in (0.3, 0.9):
            rng = np.random.default_rng(100 + q)
            steps = []
            for z in snaps:
                b0, b1 = z[f"q{q}_state0"] / SCALE, z[f"q{q}_state1"] / SCALE
                lab = rng.random(1500) < 0.3
                pts = np.where(lab, rng.choice(b1, 1500), rng.choice(b0, 1500))
                steps.append((pts, np.r_[b0, b1], np.r_[np.zeros(len(b0)), np.ones(len(b1))]))
            pi = float(np.clip(classify(steps[0][0], f0, f1).mean(), 0.02, 0.98))
            r = run(steps, f0, f1, sig2, pi, eta)
            rows.append(dict(data="real", case=f"q{q}", eta=eta, **r))
            print(rows[-1], flush=True)
    NS = 4.0
    for prof in ("q0", "q1", "q2"):
        for seed in (200, 201):
            d = make_data(prof, 4.0, seed)
            f0, f1, sig2 = d["f0"] / NS, d["f1"] / NS, d["sig2"] / NS ** 2
            for p1 in (0.5, 0.1):
                steps = [(sd["unl"][p1] / NS, sd["ev"][0] / NS, sd["ev"][1]) for sd in d["steps"]]
                pi = float(np.clip(classify(steps[0][0], f0, f1).mean(), 0.02, 0.98))
                r = run(steps, f0, f1, sig2, pi, 0.3)
                rows.append(dict(data="simulated", case=f"{prof} seed {seed} |1> {p1}", eta=0.3, **r))
                print(rows[-1], flush=True)
    rng_bits = dict(max_abs_logit_coef=RANGES["coef"], logit_coef_bits_signed=RANGES["coef"].bit_length() + 1,
                    max_abs_multiply_add=RANGES["acc"], multiply_add_bits_signed=RANGES["acc"].bit_length() + 1)
    json.dump(dict(rows=rows, ranges=rng_bits), open(out_js, "w"), indent=1)
    L = ["# Fixed-point boundary update (rtl/recentre_model.py) vs float EM+pi (adaptive_boundary_v5.em_step)", "",
         "Same unlabelled points for both, update after update. Centroid difference in cloud standard deviations; misassignment in %, "
         "mean over steps, on labelled points the update never sees. Formats: see the header of rtl/recentre_model.py.", "",
         "| data | case | eta | steps | max centroid difference (sigma) | misassignment frozen | float | fixed | largest per-step difference (pp) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['data']} | {r['case']} | {r['eta']} | {r['steps']} | {r['max_centroid_diff_sigma']:.4f} | {100*r['misassign_frozen']:.3f} | "
                 f"{100*r['misassign_float']:.3f} | {100*r['misassign_fixed']:.3f} | {100*r['max_step_misassign_diff']:.3f} |")
    L += ["", f"Largest centroid difference over all cases: {max(r['max_centroid_diff_sigma'] for r in rows):.4f} sigma.", "",
          f"Ranges for the RTL: largest |alpha|, |beta|, |gamma| = {RANGES['coef']:,} ({RANGES['coef'] / 65536:.1f} at FRAC 16, "
          f"{rng_bits['logit_coef_bits_signed']} bits signed); largest |alpha I + beta Q + gamma << 15| needs "
          f"{rng_bits['multiply_add_bits_signed']} bits signed.", "",
          "This checks the integer model against the float algorithm. The re-centring RTL does not exist yet; when it does, it must "
          "match recentre_model.py bit for bit."]
    open(out_md, "w").write("\n".join(L) + "\n")
    print(f"wrote {out_md} and {out_js}")


if __name__ == "__main__":
    main()
