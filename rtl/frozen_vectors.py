"""
frozen_vectors.py -- frozen test vectors for the classifier (rtl/discriminator.v) and the re-centring block (rtl/recentre.v).

The vectors are stored in rtl/frozen_vectors/ as the stimulus files of the file-driven testbenches, each with the expected
response computed by the bit-exact Python models, and a SHA-256 list. Nothing about them depends on a random generator at check
time, so the same files can be fed to the RTL, to a later RTL version or to another implementation.

  classifier_stimulus.txt / classifier_response.txt   one line per clock: "rst_n valid_in i q a b c" -> "valid_out state_bit"
        reset; all combinations of {-32768, -1, 0, 1, 32767} on i, q, a, b, c; sums of exactly zero and one step either side;
        3000 random cycles (random valid and occasional reset); real IBM points of snapshot 1 (q0-q2, boundary frozen at it)
  recentre_stimulus.txt / recentre_response.txt       commands "0 c0i c0q c1i c1q inv_sig2 prior n_batch" (load) and
        "1 i q eta gap" (one point) -> one line "c0i c0q c1i c1q a b c overflow" per finished load or update
        edge cases (one-sided batches around the minimum-weight rule, extreme points and centroids, eta 0 and 65535, saturating
        coefficients, logit overflow), real IBM points (q0-q2, snapshots 1, 76 and 149), and random loads

Usage (repo root):
    python rtl/frozen_vectors.py                          check checksums and that the models reproduce the stored responses
    python rtl/frozen_vectors.py --rtl                    also run the RTL (Icarus Verilog) on the stored stimulus
    python rtl/frozen_vectors.py --make --data-dir data   (re)write the vector files, once
Add --out-dir DIR to write the summary (frozen_vectors.md/json, or frozen_vectors_rtl.md with --rtl).
"""
import argparse
import glob
import hashlib
import itertools
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import discriminator_model as dm
import recentre_model as rm
from adaptive_boundary import classify
from iq_fixedpoint import SCALE, quantize, raw_to_fixed_point
from validate_recentre_rtl import Ref, edge_cases, random_cases

VEC = os.path.join(HERE, "frozen_vectors")
NAMES = ("classifier_stimulus.txt", "classifier_response.txt", "recentre_stimulus.txt", "recentre_response.txt")


# ------------------------------------------------------------------------------------------------ classifier
def classifier_stimulus(data_dir):
    rng = np.random.default_rng(20261206)
    segs = []

    def add(rst, valid, i, q, a, b, c):
        n = max(len(x) for x in (rst, valid, i, q, a, b, c) if not np.isscalar(x))
        f = lambda x: np.full(n, x, np.int64) if np.isscalar(x) else np.asarray(x, np.int64)
        segs.append(np.stack([f(rst), f(valid), f(i), f(q), f(a), f(b), f(c)], 1))

    add(np.zeros(4), np.zeros(4), 0, 0, 0, 0, 0)
    v = (-32768, -1, 0, 1, 32767)
    g = np.array(list(itertools.product(v, repeat=5)), np.int64)
    add(1, 1, g[:, 0], g[:, 1], g[:, 2], g[:, 3], g[:, 4])
    zs = np.array([(k + d, k + e) for k in range(-8, 9) for d, e in ((0, 0), (1, 0), (0, 1))], np.int64)
    add(1, 1, zs[:, 0], zs[:, 1], 1024, -1024, 0)
    n = 3000
    add(rng.random(n) > 0.01, rng.random(n) < 0.8, rng.integers(-32768, 32768, n), rng.integers(-32768, 32768, n),
        rng.integers(-32768, 32768, n), rng.integers(-32768, 32768, n), rng.integers(-32768, 32768, n))
    first = np.load(sorted(glob.glob(os.path.join(data_dir, "iq_*.npz")))[0])
    for q in (0, 1, 2):
        s0, s1 = first[f"q{q}_state0"], first[f"q{q}_state1"]
        qa, qb, qc, _ = dm.boundary_to_q15(s0.mean(), s1.mean(), SCALE)
        pts = np.r_[s0[:600], s1[:600]]
        i, qq = raw_to_fixed_point(pts)
        add(1, 1, i, qq, qa, qb, qc)
    return np.concatenate(segs)


def classifier_expect(stim):
    vo, st = dm.simulate(stim[:, 0], stim[:, 1], stim[:, 2], stim[:, 3], stim[:, 4], stim[:, 5], stim[:, 6])
    return np.stack([vo, st], 1)


# ------------------------------------------------------------------------------------------------ re-centring
def real_part(data_dir):
    files = sorted(glob.glob(os.path.join(data_dir, "iq_*.npz")))
    pick = [files[0], files[len(files) // 2], files[-1]]
    ref = Ref()
    for q in (0, 1, 2):
        snaps = [np.load(f) for f in pick]
        a0, a1 = snaps[0][f"q{q}_state0"] / SCALE, snaps[0][f"q{q}_state1"] / SCALE
        f0, f1 = a0.mean(), a1.mean()
        sig2 = 0.5 * np.mean(np.r_[np.abs(a0 - f0) ** 2, np.abs(a1 - f1) ** 2])
        rng = np.random.default_rng(100 + q)
        for k, z in enumerate(snaps):
            b0, b1 = z[f"q{q}_state0"] / SCALE, z[f"q{q}_state1"] / SCALE
            lab = rng.random(500) < 0.3
            pts = np.where(lab, rng.choice(b1, 500), rng.choice(b0, 500))
            if k == 0:
                pi = float(np.clip(classify(pts, f0, f1).mean(), 0.02, 0.98))
                inv, L = rm.constants(sig2, pi)
                ref.load(rm.centroid_to_fix(f0), rm.centroid_to_fix(f1), inv, L, 500)
            for i, qq in zip(quantize(pts.real), quantize(pts.imag)):
                ref.point(i, qq, rm.eta_q16(0.3))
    return ref


def recentre_make(data_dir):
    refs = [edge_cases(), real_part(data_dir), random_cases(np.random.default_rng(2026), n_loads=15)]
    return [l for r in refs for l in r.lines], [e for r in refs for e in r.expect]


def recentre_replay(lines):
    ref = Ref()
    for l in lines:
        p = [int(x) for x in l.split()]
        if p[0] == 0:
            ref.load((p[1], p[2]), (p[3], p[4]), p[5], p[6], p[7])
        elif p[0] == 1:
            ref.point(p[1], p[2], p[3], p[4])
        else:
            raise ValueError("only load and point commands are frozen")
    return ref.expect, ref


# ------------------------------------------------------------------------------------------------ files
def write_lines(name, rows):
    with open(os.path.join(VEC, name), "w", newline="\n") as f:
        f.write("\n".join(" ".join(str(int(x)) for x in r) for r in rows) + "\n")


def read_rows(name):
    return [tuple(int(x) for x in l.split()) for l in open(os.path.join(VEC, name)) if l.strip()]


def sha(name):
    return hashlib.sha256(open(os.path.join(VEC, name), "rb").read()).hexdigest()


def make(data_dir):
    os.makedirs(VEC, exist_ok=True)
    stim = classifier_stimulus(data_dir)
    write_lines("classifier_stimulus.txt", stim)
    write_lines("classifier_response.txt", classifier_expect(stim))
    lines, expect = recentre_make(data_dir)
    open(os.path.join(VEC, "recentre_stimulus.txt"), "w", newline="\n").write("\n".join(lines) + "\n")
    write_lines("recentre_response.txt", expect)
    with open(os.path.join(VEC, "SHA256SUMS"), "w", newline="\n") as f:
        f.write("".join(f"{sha(n)}  {n}\n" for n in NAMES))
    print("written", ", ".join(NAMES))


def run_rtl_classifier(tmp):
    sim = os.path.join(tmp, "cls.vvp")
    subprocess.run(["iverilog", "-g2012", "-o", sim, os.path.join(HERE, "discriminator_file_tb.v"), os.path.join(HERE, "discriminator.v")], check=True)
    subprocess.run(["vvp", sim, f"+stim={os.path.join(VEC, 'classifier_stimulus.txt')}", f"+resp={os.path.join(tmp, 'cls_resp.txt')}"],
                   check=True, capture_output=True)
    return [tuple(int(x) for x in l.split()) for l in open(os.path.join(tmp, "cls_resp.txt")) if l.strip()]


def run_rtl_recentre(tmp):
    d = os.path.join(tmp, "rc")
    os.makedirs(d)
    shutil.copy(os.path.join(HERE, "sigmoid_lut.mem"), d)
    shutil.copy(os.path.join(VEC, "recentre_stimulus.txt"), os.path.join(d, "stimulus.txt"))
    sim = os.path.join(d, "rc.vvp")
    subprocess.run(["iverilog", "-g2005", "-o", sim, os.path.join(HERE, "recentre.v"), os.path.join(HERE, "recentre_tb.v")], check=True)
    subprocess.run(["vvp", "-n", sim], cwd=d, check=True, capture_output=True)
    rows = [l.split() for l in open(os.path.join(d, "response.txt")) if l.strip()]
    bad = sum(r[0] in ("X", "HANG") for r in rows)
    return [tuple(int(x) for x in r) for r in rows if r[0] not in ("X", "HANG")], bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make", action="store_true")
    ap.add_argument("--rtl", action="store_true")
    ap.add_argument("--data-dir", default=os.path.join(ROOT, "data"))
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    if a.make:
        make(a.data_dir)
        return
    ok = True
    sums = dict(l.split()[::-1] for l in open(os.path.join(VEC, "SHA256SUMS")))
    hashes_ok = all(sha(n) == sums[n] for n in NAMES)
    ok &= hashes_ok
    cs = np.array(read_rows("classifier_stimulus.txt"), np.int64)
    cr = read_rows("classifier_response.txt")
    cls_model = classifier_expect(cs)
    cls_mis = int((cls_model != np.array(cr)).any(1).sum())
    rs = [l.strip() for l in open(os.path.join(VEC, "recentre_stimulus.txt")) if l.strip()]
    rr = read_rows("recentre_response.txt")
    exp, ref = recentre_replay(rs)
    rc_mis = sum(tuple(int(x) for x in e) != g for e, g in zip(exp, rr)) + abs(len(exp) - len(rr))
    ok &= cls_mis == 0 and rc_mis == 0
    info = dict(sha256_match=hashes_ok, classifier_cycles=len(cs), classifier_valid_outputs=int(sum(r[0] for r in cr)),
                classifier_model_mismatches=cls_mis, recentre_points=ref.points, recentre_loads=ref.loads, recentre_updates=ref.updates,
                recentre_outputs=len(rr), recentre_overflow_outputs=int(sum(r[7] for r in rr)), recentre_model_mismatches=int(rc_mis))
    print(f"checksums {'match' if hashes_ok else 'DIFFER'}; classifier: {len(cs):,} cycles, model mismatches {cls_mis}; "
          f"re-centring: {ref.points:,} points, {ref.loads} loads, {ref.updates} updates, {len(rr)} responses, model mismatches {rc_mis}")
    rtl = None
    if a.rtl:
        with tempfile.TemporaryDirectory() as tmp:
            got_c = run_rtl_classifier(tmp)
            got_r, bad = run_rtl_recentre(tmp)
        c_mis = sum(g != e for g, e in zip(got_c, cr)) + abs(len(got_c) - len(cr))
        r_mis = sum(g != e for g, e in zip(got_r, rr)) + abs(len(got_r) - len(rr)) + bad
        rtl = dict(classifier_rtl_mismatches=int(c_mis), recentre_rtl_mismatches=int(r_mis))
        ok &= c_mis == 0 and r_mis == 0
        print(f"RTL on the stored stimulus: classifier mismatches {c_mis}, re-centring mismatches {r_mis}")
    if a.out_dir:
        os.makedirs(a.out_dir, exist_ok=True)
        if rtl is None:
            with open(os.path.join(a.out_dir, "frozen_vectors.json"), "w", newline="\n") as f:
                json.dump(info, f, indent=1)
                f.write("\n")
            L = ["# Frozen test vectors", "", "Files in `rtl/frozen_vectors/`; checked by `rtl/frozen_vectors.py`.", "",
                 f"- SHA-256 of the four files match `SHA256SUMS`: {'yes' if hashes_ok else 'NO'}",
                 f"- Classifier: {info['classifier_cycles']:,} clock cycles ({info['classifier_valid_outputs']:,} valid outputs); the cycle-accurate model "
                 f"reproduces the stored response with {cls_mis} mismatches",
                 f"- Re-centring: {ref.points:,} points, {ref.loads} loads, {ref.updates} updates, {len(rr)} stored responses "
                 f"({info['recentre_overflow_outputs']} with the overflow flag set); the bit-exact model reproduces them with {rc_mis} mismatches"]
            open(os.path.join(a.out_dir, "frozen_vectors.md"), "w", newline="\n").write("\n".join(L) + "\n")
        else:
            L = ["# Frozen test vectors through the RTL", "", "Icarus Verilog, RTL simulation (not the board); stimulus from `rtl/frozen_vectors/`.", "",
                 f"- Classifier (`rtl/discriminator.v`): {len(cs):,} clock cycles, response differs from the stored one in {rtl['classifier_rtl_mismatches']} lines",
                 f"- Re-centring (`rtl/recentre.v`): {ref.points:,} points, {ref.loads} loads, {len(rr)} stored responses, "
                 f"{rtl['recentre_rtl_mismatches']} mismatches (including any X or hang line)"]
            open(os.path.join(a.out_dir, "frozen_vectors_rtl.md"), "w", newline="\n").write("\n".join(L) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
