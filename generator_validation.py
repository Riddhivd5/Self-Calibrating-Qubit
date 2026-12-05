"""
generator_validation.py  --  the generator checks of notebooks/validate_generator.ipynb as a script, with saved outputs.

1. Generator at t = 0 against Lienhard et al., Phys. Rev. Applied 17, 014024 (2022), Table V (R, F_ach).
2. Generator qubit profiles at t = 0 against the 149 ibm_fez snapshots: R = (separation / sigma)^2 and assignment error.
3. Drift over time: shift of the boundary midpoint along the t = 0 centroid axis, in cloud sigma, real snapshots against the
   refit generator (5 seeds) sampled at the same times. In-sample: the generator was fitted to these snapshots.

Statistics follow analysis/validate_lienhard.py and the notebook exactly (same functions, seeds and shot counts), so the
printed numbers are the notebook's.

Usage (repo root): python generator_validation.py [--data data] [--out-dir results/generator_validation]
Writes generator_validation.json and generator_validation.md.
"""
import argparse
import glob
import json
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "analysis"))

import selfcal_readout as sr
from validate_lienhard import REFERENCE, generator_stats, real_stats


def reference(iq0, iq1):
    c0, c1 = iq0.mean(), iq1.mean()
    u = (c1 - c0) / abs(c1 - c0)
    sig = 0.5 * (((iq0 - c0) * np.conj(u)).real.std() + ((iq1 - c1) * np.conj(u)).real.std())
    return u, (c0 + c1) / 2, sig


def axis_shift(iq0, iq1, ref):
    u, mid0, sig = ref
    m = (iq0.mean() + iq1.mean()) / 2
    return ((m - mid0) * np.conj(u)).real / sig


def drift(data, q, seeds=5, n_shots=2000):
    files = sorted(glob.glob(os.path.join(data, "iq_*.npz")))
    metas = sorted(glob.glob(os.path.join(data, "metadata_*.json")))
    t = np.array([datetime.fromisoformat(json.load(open(m))["timestamp_utc"]).timestamp() for m in metas])
    hours = (t - t[0]) / 3600
    z0 = np.load(files[0])
    ref = reference(z0[f"q{q}_state0"], z0[f"q{q}_state1"])
    real = np.array([axis_shift(np.load(f)[f"q{q}_state0"], np.load(f)[f"q{q}_state1"], ref) for f in files])
    gen_all = []
    for seed in range(seeds):
        gen = sr.make_generator(f"q{q}", seed=seed)
        a0, s0 = gen.generate_shots(n_shots=n_shots, t_hours=0.0)
        gref = reference(a0[s0 == 0], a0[s0 == 1])
        for h in hours:
            a, s = gen.generate_shots(n_shots=n_shots, t_hours=float(h))
            gen_all.append(axis_shift(a[s == 0], a[s == 1], gref))
    g = np.array(gen_all)
    stat = lambda x: dict(mean=round(float(np.mean(x)), 2), abs_median=round(float(np.median(np.abs(x))), 2),
                          abs_max=round(float(np.max(np.abs(x))), 2))
    return dict(real=stat(real), generator=stat(g), seeds=seeds, n_shots=n_shots, snapshots=len(files))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data"))
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "results", "generator_validation"))
    a = ap.parse_args()

    g = generator_stats(profile="generic")
    good = [r["R"] for k, r in REFERENCE.items() if k != "q2"]
    real, nfiles = real_stats(a.data)
    out = dict(
        generator_t0=dict(R=round(g["R"], 1), sqrt_R=round(g["sep_over_sigma"], 2), F_gauss=round(float(g["F_gauss"]), 3)),
        lienhard=REFERENCE,
        lienhard_well_separated_R=[min(good), max(good)],
        inside_well_separated=bool(min(good) <= g["R"] <= max(good)),
        snapshots=nfiles,
        profiles={}, drift={},
    )
    for q in (0, 1, 2):
        gp, r = generator_stats(profile=f"q{q}"), real[q]
        out["profiles"][f"q{q}"] = dict(
            generator_R=round(gp["R"], 1), real_R_median=round(float(np.median(r[:, 0])), 1),
            real_R_range=[round(float(r[:, 0].min()), 1), round(float(r[:, 0].max()), 1)],
            generator_error=round(1 - gp["F_empirical"], 4), real_error_median=round(float(np.median(r[:, 2])), 4))
        out["drift"][f"q{q}"] = drift(a.data, q)

    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "generator_validation.json"), "w", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")

    L = ["# Generator validation", "",
         "Written by `generator_validation.py` (same statistics as `analysis/validate_lienhard.py` and "
         "`notebooks/validate_generator.ipynb`). R = (separation / sigma)^2, sigma along the axis joining the two centroids, "
         "about each cloud's own mean.", "",
         "## 1. Generator at t = 0 vs Lienhard et al. (2022), Table V", "",
         "| | sqrt(R) | R | F_ach |", "|---|---|---|---|"]
    for q, r in REFERENCE.items():
        L.append(f"| Lienhard {q} | {r['R'] ** .5:.2f} | {r['R']:.2f} | {r['F_ach']:.3f} |")
    gt = out["generator_t0"]
    L += [f"| generator | {gt['sqrt_R']:.2f} | {gt['R']:.1f} | {gt['F_gauss']:.3f} |", "",
          f"Inside the range of Lienhard's well-separated qubits (R {min(good):.1f}-{max(good):.1f}): "
          f"{'yes' if out['inside_well_separated'] else 'no'}. Different device: the test is same regime, not identical.", "",
          f"## 2. Generator qubit profiles at t = 0 vs the {nfiles} ibm_fez snapshots", "",
          "| qubit | generator R | real R, median [range] | generator error | real error, median |", "|---|---|---|---|---|"]
    for q, p in out["profiles"].items():
        L.append(f"| {q} | {p['generator_R']:.1f} | {p['real_R_median']:.1f} [{p['real_R_range'][0]:.1f}-{p['real_R_range'][1]:.1f}] | "
                 f"{100 * p['generator_error']:.2f}% | {100 * p['real_error_median']:.2f}% |")
    L += ["", "Real errors on q0 and q2 sit above the generator's: real clouds have heavier-than-Gaussian tails; the generator's "
          "clouds are Gaussian at t = 0.", "",
          "## 3. Drift over time: boundary-midpoint shift along the t = 0 centroid axis (cloud sigma)", "",
          "In-sample: the generator's drift was fitted to these snapshots (`analysis/refit_generator.py`). Generator: 5 seeds pooled, "
          "2000 shots per sample.", "",
          "| qubit | real mean | real median abs | real max abs | generator mean | generator median abs | generator max abs |",
          "|---|---|---|---|---|---|---|"]
    for q, d in out["drift"].items():
        r, gg = d["real"], d["generator"]
        L.append(f"| {q} | {r['mean']:+.2f} | {r['abs_median']:.2f} | {r['abs_max']:.2f} | {gg['mean']:+.2f} | "
                 f"{gg['abs_median']:.2f} | {gg['abs_max']:.2f} |")
    L += ["", "Generator wander matches q2, is larger than real on q1, and misses the steady offset of q0. "
          "The real-replay results do not use the generator."]
    with open(os.path.join(a.out_dir, "generator_validation.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
