"""
validate_recentre_rtl.py -- validate rtl/recentre.v in RTL simulation (Icarus Verilog) against the bit-exact model
rtl/recentre_model.py. After every load and every batch update the RTL centroids, discriminator coefficients and overflow flag
must equal the model's.

  real      every IBM snapshot, q0-q2, eta 0.3 and 0.9, 1500 unlabelled points per update (30% |1>), centroids carried on
  sim       adaptive_boundary_v5.make_data drift (q0-q2, strength 4, seed 200, |1> share 0.5 and 0.1), eta 0.3
  random    random centroids, constants, batch lengths, eta changing per batch, uniformly random points, random gaps
  edges     one-sided batches around the minimum-weight rule, extreme points and centroids, eta 0 and 65535,
            saturation of the discriminator coefficients, logit-coefficient overflow
  restart   load and reset in the middle of a batch
Also: misassignment of the Q1.15 discriminator coefficients against the float centroid classifier on the labelled real points.

Usage (repo root):  python rtl/validate_recentre_rtl.py --out-dir results/<new folder>
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import discriminator_model as dm
import recentre_model as rm
from adaptive_boundary import classify
from adaptive_boundary_v5 import make_data
from iq_fixedpoint import SCALE, quantize


class Ref:
    """Window-level reference for recentre.v: the model plus the RTL's documented overflow rule."""

    def __init__(self):
        self.lines, self.expect = [], []
        self.points = self.updates = self.loads = self.kept = 0
        self.dead = True
        self.completed = False

    def _emit(self):
        a, b, g = rm.logit_coefs(*self.c, self.inv, self.L)
        ov = not all(-(1 << 24) <= x < (1 << 24) for x in (a, b))
        self.expect.append((*self.c[0], *self.c[1], *rm.discriminator_coefs(*self.c), int(ov)))
        self.dead = ov

    def load(self, c0, c1, inv, L, nb, abort=False):
        """abort: issue the load without waiting; only used right after the point that completes a batch, so that update is lost."""
        if abort:
            assert self.completed
            self.expect.pop()
            self.updates -= 1
        self.completed = False
        self.c = (tuple(int(v) for v in c0), tuple(int(v) for v in c1))
        self.inv, self.L, self.nb = int(inv), int(L), int(nb)
        self.buf = []
        self.loads += 1
        self.lines.append(f"{3 if abort else 0} {self.c[0][0]} {self.c[0][1]} {self.c[1][0]} {self.c[1][1]} {self.inv} {self.L} {self.nb}")
        self._emit()

    def reset(self):
        self.lines.append("2")
        self.dead, self.buf = True, []

    def point(self, i, q, eta, gap=0):
        self.lines.append(f"1 {int(i)} {int(q)} {int(eta)} {int(gap)}")
        self.points += 1
        self.completed = False
        if self.dead:
            return
        self.buf.append((int(i), int(q)))
        if len(self.buf) == self.nb:
            p = np.array(self.buf, np.int64)
            a, b, g = rm.logit_coefs(*self.c, self.inv, self.L)
            s = rm.batch_sums(p[:, 0], p[:, 1], a, b, g)
            self.kept += (s["R1"] <= rm.MIN_WEIGHT) + (s["n"] * rm.R_ONE - s["R1"] <= rm.MIN_WEIGHT)
            self.c = rm.em_update(self.c[0], self.c[1], s, int(eta))
            self.buf = []
            self.updates += 1
            self.completed = True
            self._emit()


def run(name, ref, tmp, sim):
    t0 = time.time()
    open(os.path.join(tmp, "stimulus.txt"), "w").write("\n".join(ref.lines) + "\n")
    out = subprocess.run(["vvp", "-n", sim], cwd=tmp, check=True, capture_output=True, text=True).stdout.split("\n")
    rows = [l.split() for l in open(os.path.join(tmp, "response.txt"))]
    bad_lines = sum(1 for r in rows if r[0] in ("X", "HANG"))
    got = [tuple(int(v) for v in r) for r in rows if r[0] not in ("X", "HANG")]
    mism = sum(g != tuple(int(v) for v in e) for g, e in zip(got, ref.expect))
    stat = [l.split() for l in out if l.startswith("clocks")][0]
    res = dict(test=name, clocks=int(stat[1]), longest_busy_clocks=int(stat[3]), points=ref.points, loads=ref.loads,
               updates=ref.updates, centroids_kept_by_min_weight=int(ref.kept), outputs_expected=len(ref.expect),
               outputs_rtl=len(got), overflow_outputs=sum(e[7] for e in ref.expect), mismatches=int(mism),
               x_or_hang=bad_lines, seconds=round(time.time() - t0, 1))
    res["pass"] = len(got) == len(ref.expect) and not mism and not bad_lines
    print(f"{name:8s} points {ref.points:>9,}  updates {ref.updates:>5}  outputs {len(got):>5}/{len(ref.expect):<5} kept {ref.kept:>3} "
          f"overflow {res['overflow_outputs']:>2}  mismatches {mism}  X/hang {bad_lines}  busy_max {res['longest_busy_clocks']}  "
          f"{'PASS' if res['pass'] else 'FAIL'}  ({res['seconds']} s)", flush=True)
    return res


def real_cases(data_dir, files_limit=None):
    files = sorted(glob.glob(os.path.join(data_dir, "iq_*.npz")))[:files_limit]
    ref = Ref()
    quant = []
    for q in (0, 1, 2):
        snaps = [np.load(f) for f in files]
        a0, a1 = snaps[0][f"q{q}_state0"] / SCALE, snaps[0][f"q{q}_state1"] / SCALE
        f0, f1 = a0.mean(), a1.mean()
        sig2 = 0.5 * np.mean(np.r_[np.abs(a0 - f0) ** 2, np.abs(a1 - f1) ** 2])
        for eta in (0.3, 0.9):
            rng = np.random.default_rng(100 + q)
            diff = tot = 0
            err_c = err_d = 0
            for k, z in enumerate(snaps):
                b0, b1 = z[f"q{q}_state0"] / SCALE, z[f"q{q}_state1"] / SCALE
                lab = rng.random(1500) < 0.3
                pts = np.where(lab, rng.choice(b1, 1500), rng.choice(b0, 1500))
                if k == 0:
                    pi = float(np.clip(classify(pts, f0, f1).mean(), 0.02, 0.98))
                    inv, L = rm.constants(sig2, pi)
                    ref.load(rm.centroid_to_fix(f0), rm.centroid_to_fix(f1), inv, L, 1500)
                # boundary quality before this update, on all labelled points of the snapshot
                ev = np.r_[b0, b1]
                st = np.r_[np.zeros(len(b0)), np.ones(len(b1))]
                EI, EQ = quantize(ev.real), quantize(ev.imag)
                dd = dm.classify(EI, EQ, *rm.discriminator_coefs(*ref.c))
                dc = classify(ev, *(rm.centroid_to_float(c) for c in ref.c))
                diff += int((dd != dc).sum()); tot += len(ev)
                err_d += int((dd != st).sum()); err_c += int((dc != st).sum())
                for i, qq in zip(quantize(pts.real), quantize(pts.imag)):
                    ref.point(i, qq, rm.eta_q16(eta))
            quant.append(dict(qubit=q, eta=eta, points=tot, decisions_differ=diff,
                              misassign_pct_float_classifier=100 * err_c / tot, misassign_pct_q15_discriminator=100 * err_d / tot))
    return ref, quant


def sim_cases():
    ref = Ref()
    for prof in ("q0", "q1", "q2"):
        d = make_data(prof, 4.0, 200)
        f0, f1, sig2 = d["f0"] / 4, d["f1"] / 4, d["sig2"] / 16
        for p1 in (0.5, 0.1):
            pi = float(np.clip(classify(d["steps"][0]["unl"][p1] / 4, f0, f1).mean(), 0.02, 0.98))
            ref.load(rm.centroid_to_fix(f0), rm.centroid_to_fix(f1), *rm.constants(sig2, pi), 1500)
            for sd in d["steps"]:
                pts = sd["unl"][p1] / 4
                for i, q in zip(quantize(pts.real), quantize(pts.imag)):
                    ref.point(i, q, rm.eta_q16(0.3))
    return ref


def random_cases(rng, n_loads=400):
    ref = Ref()
    for _ in range(n_loads):
        scale = 2.0 ** rng.uniform(-6, 0)
        c = [rng.integers(-(1 << 23), 1 << 23, 2) for _ in range(2)]
        c = [(v * scale).astype(np.int64) for v in c]
        w = max(1, int(np.abs(c[1] - c[0]).max()))
        inv_max = min((1 << 28) - 1, int(((1 << 24) - 1) * (1 << 23) / w))          # largest inv_sig2 without overflow
        inv = int(2 ** rng.uniform(0, np.log2(max(2, inv_max))))
        L = int(rng.integers(-300000, 300000))
        nb = int(rng.choice([1, 2, 10, 11, 12, 33, 100, 257]))
        ref.load(c[0], c[1], inv, L, nb)
        for _batch in range(int(rng.integers(1, 6))):
            eta = int(rng.integers(0, 65536))
            near = rng.random() < 0.6
            for _p in range(nb):
                if near:
                    cc = c[int(rng.random() < 0.4)] >> 8
                    pt = np.clip(cc + rng.normal(0, 800, 2), -32768, 32767).astype(int)
                else:
                    pt = rng.integers(-32768, 32768, 2)
                ref.point(pt[0], pt[1], eta, int(rng.integers(0, 4)) if rng.random() < 0.2 else 0)
    return ref


def edge_cases():
    ref = Ref()
    fx = lambda x: int(round(x * (1 << 23)))
    c0, c1 = (fx(-0.3), 0), (fx(0.3), 0)
    inv, L = rm.constants(0.01, 0.5)
    # all points deep in one cloud: the other centroid has no weight; n = 10, 11 and 12 straddle the minimum-weight rule
    for nb in (1, 10, 11, 12, 20):
        for centre in (0.3, -0.3):
            ref.load(c0, c1, inv, L, nb)
            for _ in range(2):
                for k in range(nb):
                    ref.point(int((centre + 0.001 * k) * 32768), 100, 58982)
    # extreme points, centroids at the limits, eta 0 and maximum
    lim = ((1 << 23) - 1, -(1 << 23))
    for a0, a1 in (((lim[1], lim[1]), (lim[0], lim[0])), ((lim[0], lim[0]), (lim[1], lim[1])), ((0, 0), (0, 0))):
        for eta in (0, 1, 65535):
            ref.load(a0, a1, 200, 0, 40)
            for k in range(80):
                ref.point(-32768 if k % 3 else 32767, 32767 if k % 5 else -32768, eta)
    # saturating discriminator coefficients and extreme priors
    for L_ in (-(1 << 23), (1 << 23) - 1):
        ref.load((lim[1], 0), (lim[0], 0), 3, L_, 25)
        for k in range(50):
            ref.point(int(32767 * np.cos(k)), int(32767 * np.sin(k)), 30000)
    # overflow of the logit coefficients: flagged, points ignored, next load recovers
    ref.load(c0, c1, (1 << 28) - 1, 0, 15)
    for k in range(40):
        ref.point(1000, 1000, 30000)
    ref.load(c0, c1, inv, L, 15)
    for k in range(45):
        ref.point(int(0.3 * 32768) * (1 if k % 2 else -1), 5, 30000)
    return ref


def restart_cases(rng):
    ref = Ref()
    fx = lambda x: int(round(x * (1 << 23)))
    inv, L = rm.constants(0.01, 0.3)
    for k in range(40):
        ref.load((fx(-0.3), fx(0.01 * k / 40)), (fx(0.3), 0), inv, L, 50)
        for _ in range(int(rng.integers(0, 130))):
            ref.point(int(rng.normal(0.3 if rng.random() < 0.3 else -0.3, 0.1) * 32768), int(rng.normal(0, 3000)), 40000)
        if k % 4 == 3:
            ref.reset()
            for _ in range(5):                          # not configured: accepted and ignored
                ref.point(100, 100, 40000)
    for k in range(30):                                 # load while the update of the batch just completed is still running
        ref.load((fx(-0.3), 0), (fx(0.3), 0), inv, L, 20)
        for _ in range(20):
            ref.point(int(rng.normal(0.3 if rng.random() < 0.5 else -0.3, 0.1) * 32768), 0, 40000)
        ref.load((fx(-0.2), fx(0.001 * k)), (fx(0.2), 0), inv, L, 20, abort=True)
        for _ in range(20):
            ref.point(int(rng.normal(0.2 if rng.random() < 0.5 else -0.2, 0.1) * 32768), 0, 40000)
    return ref


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--quick", action="store_true", help="first 10 snapshots only")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out_md, out_js = os.path.join(a.out_dir, "recentre_rtl_validation.md"), os.path.join(a.out_dir, "recentre_rtl_validation.json")
    if (os.path.exists(out_md) or os.path.exists(out_js)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    rng = np.random.default_rng(2026)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        sim = os.path.join(tmp, "sim.vvp")
        subprocess.run(["iverilog", "-g2005", "-o", sim, os.path.join(HERE, "recentre.v"), os.path.join(HERE, "recentre_tb.v")], check=True)
        shutil.copy(os.path.join(HERE, "sigmoid_lut.mem"), tmp)
        lut = np.array([int(x, 16) for x in open(os.path.join(HERE, "sigmoid_lut.mem")).read().split()])
        assert np.array_equal(lut, rm.SIGMOID_LUT), "sigmoid_lut.mem differs from the model table"
        results.append(run("edges", edge_cases(), tmp, sim))
        results.append(run("restart", restart_cases(rng), tmp, sim))
        results.append(run("random", random_cases(rng), tmp, sim))
        results.append(run("sim", sim_cases(), tmp, sim))
        ref, quant = real_cases(a.data_dir, 10 if a.quick else None)
        results.append(run("real", ref, tmp, sim))
    ok = all(r["pass"] for r in results)
    iv = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    json.dump(dict(iverilog=iv, rtl=results, q15_discriminator=quant, all_pass=ok), open(out_js, "w"), indent=1)
    L = ["# RTL validation of the boundary re-centring (rtl/recentre.v)", "",
         f"RTL simulation with {iv}. After every load and batch update the RTL centroids, discriminator coefficients and overflow "
         "flag are compared with the bit-exact model rtl/recentre_model.py. Simulation only: no board run, no timing numbers.", "",
         f"Total: {sum(r['clocks'] for r in results):,} clocks, {sum(r['points'] for r in results):,} points, "
         f"{sum(r['updates'] for r in results):,} batch updates, {sum(r['mismatches'] for r in results)} mismatches. "
         f"{'All tests pass.' if ok else 'FAILURES: see table.'}", "",
         "| test | points | updates | outputs (RTL / model) | centroids kept (low weight) | overflow outputs | mismatches | X or hang |",
         "|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['test']} | {r['points']:,} | {r['updates']} | {r['outputs_rtl']} / {r['outputs_expected']} | "
                 f"{r['centroids_kept_by_min_weight']} | {r['overflow_outputs']} | {r['mismatches']} | {r['x_or_hang']} |")
    L += ["", f"Longest busy stretch (coefficients or batch update): {max(r['longest_busy_clocks'] for r in results)} clocks.", "",
          "## Q1.15 discriminator coefficients vs float centroid classifier (real points, boundary before each update)", "",
          "| qubit | eta | labelled points | decisions that differ | misassignment float (%) | misassignment Q1.15 (%) |", "|---|---|---|---|---|---|"]
    for r in quant:
        L.append(f"| q{r['qubit']} | {r['eta']} | {r['points']:,} | {r['decisions_differ']} | {r['misassign_pct_float_classifier']:.4f} | "
                 f"{r['misassign_pct_q15_discriminator']:.4f} |")
    open(out_md, "w").write("\n".join(L) + "\n")
    print(f"\nwrote {out_md} and {out_js}; all pass: {ok}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
