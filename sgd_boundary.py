"""
sgd_boundary.py -- mechanism (b) of the problem statement, as a software model: a label-free, per-sample stochastic update of
the decision boundary, compared with the batch EM+pi update (mechanism (a), adaptive_boundary_v5.em_step) on the same data.

Update, one IQ point x at a time (no labels, no batch, no division):
    r   = sigmoid( log(pi / (1 - pi)) + (|x - c0|^2 - |x - c1|^2) / (2 sig2) )      same responsibility as em_step
    c1 <- c1 + gamma * r * (x - c1)
    c0 <- c0 + gamma * (1 - r) * (x - c0)
Its stationary point is E[r x] / E[r], the EM fixed point, so it is stochastic-approximation (online) EM. gamma is a power of
two, which is a shift in hardware; the batch EM step needs two divisions per centroid per update. pi and sig2 are fixed
exactly as in v5 (pi from the first stream with the calibrated boundary, clipped to [0.02, 0.98]; sig2 from calibration).

Protocol (as in adaptive_boundary_v5.py): gamma is chosen on tuning seeds 0-2 by median recovery, then every arm is scored on
held-out seeds 200+. Scores are misassignment on fresh labelled points at each step, both
    same window  the boundary after this step's unlabelled points
    online       the boundary from before this step's points (what the readout actually used during the step)
recovery = (mean frozen - mean arm) / (mean frozen - mean oracle); not reported when the gap is below 0.2 percentage points.
Points within a step are presented in a random order (a real stream interleaves |0> and |1>).

Scenarios (simulated only, no IBM data): controlled step and slow ramp of 1 cloud sigma on q1 (as in Table I), and the v1.5
stress-test profiles q0, q1, q2 at drift strength 4 (as in adaptive_boundary_v5.py); unlabelled |1> share 0.5, 0.3 and 0.1.

Usage (repo root):  python sgd_boundary.py --out-dir results/<new folder>      (about 5 minutes)
Outputs: sgd_boundary.md, sgd_boundary.csv, run_config.json
"""
import argparse
import csv
import json
import math
import os
import sys
import time

import numpy as np

import adaptive_boundary_v5 as v5
from adaptive_boundary import classify, misassign

GAMMAS = (2 ** -6, 2 ** -7, 2 ** -8, 2 ** -9, 2 ** -10)
SCENARIOS = ("step_q1", "slow_q1", "stress_q0", "stress_q1", "stress_q2")
ARMS = ("frozen", "oracle", "em_pi", "em_pi_fast", "em_pi_tuned", "sgd")
ETAS = (0.3, 0.5, 0.7, 0.9, 1.0)


def make(scen, seed):
    if scen.startswith("stress_"):
        return v5.make_data(scen.split("_")[1], 4.0, seed)
    from ler_comparison import make_data_from
    from iq_generator_controlled import make_controlled
    kind = scen.split("_")[0]
    return make_data_from(lambda: make_controlled("q1", seed=seed, kind=kind, shift_sigma=1.0, t_on=168.0 / 3, hours=168.0),
                          seed, hours=168.0, step=4.0)


def sgd_pass(pts, c0, c1, lpi, inv2s, gamma):
    """One pass over the points in the given order. Plain loop on purpose: it is the per-sample hardware behaviour."""
    for x in pts:
        z = lpi + (abs(x - c0) ** 2 - abs(x - c1) ** 2) * inv2s
        r = 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z))))
        c1 += gamma * r * (x - c1)
        c0 += gamma * (1.0 - r) * (x - c0)
    return c0, c1


def run(data, p1, gamma, eta_tuned=0.9):
    f0, f1, sig2 = data["f0"], data["f1"], data["sig2"]
    pi = float(np.clip(classify(data["steps"][0]["unl"][p1], f0, f1).mean(), 0.02, 0.98))
    lpi, inv2s = math.log(pi / (1 - pi)), 1.0 / (2 * sig2)
    rng = np.random.default_rng(77_000 + data["seed"] * 10 + int(p1 * 10))
    S = {a: [f0, f1] for a in ARMS}
    same = {a: [] for a in ARMS}
    online = {a: [] for a in ARMS}
    for sd in data["steps"]:
        eiq, est = sd["ev"]
        ciq, cst = sd["cal"]
        for a in ARMS:
            online[a].append(misassign(eiq, est, *S[a]))
        pts = sd["unl"][p1][rng.permutation(len(sd["unl"][p1]))]
        for a, eta in (("em_pi", 0.3), ("em_pi_fast", 0.9), ("em_pi_tuned", eta_tuned)):
            n0, n1 = v5.em_step(pts, S[a][0], S[a][1], pi, sig2)
            S[a] = [(1 - eta) * S[a][0] + eta * n0, (1 - eta) * S[a][1] + eta * n1]
        S["sgd"] = list(sgd_pass(pts, S["sgd"][0], S["sgd"][1], lpi, inv2s, gamma))
        S["oracle"] = [ciq[cst == 0].mean(), ciq[cst == 1].mean()]
        for a in ARMS:
            same[a].append(misassign(eiq, est, *S[a]))
    return {k: {a: np.array(v) for a, v in d.items()} for k, d in (("same", same), ("online", online))}


def recovery(r, arm):
    den = r["frozen"].mean() - r["oracle"].mean()
    return np.nan if den < 0.002 else (r["frozen"].mean() - r[arm].mean()) / den


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--tune-seeds", type=int, default=3)
    ap.add_argument("--test-seeds", type=int, default=8)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out_md, out_csv = os.path.join(a.out_dir, "sgd_boundary.md"), os.path.join(a.out_dir, "sgd_boundary.csv")
    if (os.path.exists(out_md) or os.path.exists(out_csv)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    t0 = time.time()
    json.dump(dict(args=vars(a), cmd=" ".join(sys.argv), gammas=GAMMAS, numpy=np.__version__, time=time.strftime("%Y-%m-%d %H:%M:%S")),
              open(os.path.join(a.out_dir, "run_config.json"), "w"), indent=1)

    # ---- tune gamma on seeds 0..tune-1 (median online recovery over all scenarios and |1> shares)
    tune = [(s, make(s, seed)) for s in SCENARIOS for seed in range(a.tune_seeds)]
    score = {}
    for g in GAMMAS:
        rec = [recovery(run(d, p1, g)["online"], "sgd") for _, d in tune for p1 in v5.P1S]
        score[g] = float(np.nanmedian(rec))
        print(f"tuning gamma 2^{int(round(math.log2(g)))}: median online recovery {score[g]:.3f}", flush=True)
    gbest = max(score, key=score.get)
    print(f"chosen gamma = 2^{int(round(math.log2(gbest)))}", flush=True)
    escore = {}
    for e in ETAS:              # the batch EM step size gets the same tuning protocol, so the comparison is fair
        rec = [recovery(run(d, p1, gbest, e)["online"], "em_pi_tuned") for _, d in tune for p1 in v5.P1S]
        escore[e] = float(np.nanmedian(rec))
        print(f"tuning EM eta {e}: median online recovery {escore[e]:.3f}", flush=True)
    ebest = max(escore, key=escore.get)
    print(f"chosen EM eta = {ebest}", flush=True)

    # ---- held-out seeds
    rows = []
    for s in SCENARIOS:
        data = [make(s, 200 + k) for k in range(a.test_seeds)]
        for p1 in v5.P1S:
            R = [run(d, p1, gbest, ebest) for d in data]
            for mode in ("online", "same"):
                gap = np.mean([(r[mode]["frozen"].mean() - r[mode]["oracle"].mean()) * 100 for r in R])
                for arm in ARMS:
                    rec = np.array([recovery(r[mode], arm) for r in R])
                    fin = np.isfinite(rec)
                    rows.append(dict(scenario=s, p_state1=p1, scoring=mode, arm=arm,
                                     misassign_pct=float(np.mean([r[mode][arm].mean() for r in R]) * 100), gap_pp=float(gap),
                                     median_recovery=float(np.median(rec[fin])) if fin.any() else np.nan,
                                     q25=float(np.percentile(rec[fin], 25)) if fin.any() else np.nan,
                                     q75=float(np.percentile(rec[fin], 75)) if fin.any() else np.nan, runs=int(fin.sum())))
            print(f"{s} p1={p1}: done", flush=True)
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    fmt = lambda x: "-" if not np.isfinite(x) else f"{x:+.2f}"
    L = ["# Mechanism (b): label-free per-sample SGD vs batch EM+pi (software model)", "",
         f"gamma tuned on seeds 0-{a.tune_seeds - 1} (median online recovery over all scenarios): "
         + ", ".join(f"2^{int(round(math.log2(g)))} -> {score[g]:.3f}" for g in GAMMAS)
         + f". Chosen: gamma = 2^{int(round(math.log2(gbest)))}. EM step size tuned the same way: "
         + ", ".join(f"{e} -> {escore[e]:.3f}" for e in ETAS) + f"; chosen eta = {ebest}. Held-out seeds 200-{199 + a.test_seeds}, 43 steps of 4 h, "
         "1500 unlabelled points per step, misassignment on 3000 fresh labelled points per step.", "",
         "Median recovery over runs [IQR]; '-' = frozen-to-oracle gap below 0.2 percentage points. em_pi = batch EM, eta 0.3; "
         "em_pi_fast = batch EM, eta 0.9 (the paper's adaptive arm); em_pi_tuned = batch EM with eta tuned like gamma; "
         "sgd = per-sample update, no division. (n) = runs with a gap of at least 0.2 percentage points, out of the held-out seeds.", ""]
    for mode, title in (("online", "Online (boundary from before the step's points)"), ("same", "Same window (boundary after the step's points)")):
        L += [f"## {title}", "", "| scenario | |1> share | gap (pp) | frozen % | oracle % | em_pi | em_pi_fast | em_pi_tuned | sgd |", "|---|---|---|---|---|---|---|---|---|"]
        for s in SCENARIOS:
            for p1 in v5.P1S:
                R = {r["arm"]: r for r in rows if r["scenario"] == s and r["p_state1"] == p1 and r["scoring"] == mode}
                cell = lambda arm: (f"{fmt(R[arm]['median_recovery'])} [{fmt(R[arm]['q25'])}, {fmt(R[arm]['q75'])}] ({R[arm]['runs']})"
                                    if R[arm]["runs"] else "-")
                L.append(f"| {s} | {p1} | {R['frozen']['gap_pp']:.2f} | {R['frozen']['misassign_pct']:.2f} | {R['oracle']['misassign_pct']:.2f} | "
                         f"{cell('em_pi')} | {cell('em_pi_fast')} | {cell('em_pi_tuned')} | {cell('sgd')} |")
        L.append("")
    L += ["## Notes", "",
          "- The oracle is itself an estimate (centroids of 2000 labelled points), and in the online table it is also one step behind, "
          "so an adaptive arm can score slightly above +1.00; that is sampling noise, not better than perfect calibration.",
          "- Software model in floating point. A fixed-point version and its RTL do not exist yet.",
          "- Misassignment only; the effect on logical error rate is not simulated here (ler_comparison.py has no SGD arm).",
          "- gamma is a single value for all scenarios, chosen on separate seeds; em_pi (0.3) and em_pi_fast (0.9) use the v5 step sizes, and tuning the EM step size the same way as gamma also selects 0.9, so em_pi_tuned equals em_pi_fast here.",
          f"- Run time {time.time() - t0:.0f} s."]
    open(out_md, "w").write("\n".join(L) + "\n")
    print(f"wrote {out_md} and {out_csv}")


if __name__ == "__main__":
    main()
