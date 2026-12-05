"""
validate_attribution_rtl.py -- RTL simulation of rtl/attribution.v (Icarus Verilog) against the bit-exact model
rtl/attribution_model.py: every window's reference flag, F, T, dF, dT, score and decision must match.

  edges    1-3 shot windows: no events, every event, single events, then random; trained and random configurations
  random   windows of 1-60 shots at random event densities, random configurations (signs, extreme coefficients)
  stim     the saved Stim windows: at each readout-error level, its 6 reference windows and one window of every drift kind
           and level (1500 shots each), back to back with no idle clocks
  max      2000-shot and 65535-shot windows with no events or every event, the largest coefficients (widths and signs)
  restart  start in the middle of a window, then complete windows
  overrun  windows too short for the evaluation: the overrun flag must rise (results not compared)

Usage (repo root): python rtl/validate_attribution_rtl.py --config-dir results/attribution_fixed_point --out-dir results/<new folder>
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import attribution_model as am

GAP = 8000          # idle clocks after a short window: more than one evaluation


def cfg_lines(coef):
    bias, af, at = coef
    return [f"c {addr} {v & ((1 << 64) - 1):x}" for addr, v in ((0, bias), (1, af), (2, at))]


class Test:
    def __init__(self, name):
        self.name, self.lines, self.expect, self.windows = name, [], [], 0

    def config(self, coef):
        am.check_ranges(1, coef)
        self.coef = tuple(coef)
        self.lines += cfg_lines(coef)

    def start(self, n):
        self.n = n
        self.att = am.Attribution(self.coef)
        self.lines.append(f"s {n}")

    def window(self, det, gap_after=0, expect=True):
        det = np.asarray(det, np.uint8)
        assert det.shape == (self.n, am.DETS)
        words = am.beats_of(det)
        for j, w in enumerate(words):
            self.lines.append(f"b {w:x} {gap_after if j == len(words) - 1 else 0}")
        if expect:
            r = self.att.window(*am.features_int(det, PAIRS))
            self.expect.append((r["ref"], r["F"], r["T"], r["dF"], r["dT"], r["score"], r["readout"]))
        self.windows += 1


def rand_cfg(rng):
    big = lambda: int(rng.integers(-(1 << 31), 1 << 31))
    return (int(rng.integers(-(1 << 63), 1 << 63)) >> int(rng.integers(0, 40)), big(), big())


def build(cfg, windows_npz, rng):
    c0 = (cfg["coef"]["bias"], cfg["coef"]["af"], cfg["coef"]["at"])
    tests = []
    t = Test("edges")
    for coef in (c0, rand_cfg(rng), (-(1 << 63), -(1 << 31), -(1 << 31)), ((1 << 63) - 1, (1 << 31) - 1, (1 << 31) - 1)):
        t.config(coef)
        for n in (1, 2, 3):
            t.start(n)
            dets = [np.zeros((n, 120)), np.ones((n, 120)), np.eye(120)[rng.integers(0, 120, n)]] + \
                   [rng.random((n, 120)) < rng.uniform(0, 0.6) for _ in range(6)]
            for det in dets:                                       # 6 reference windows, then 3 decided windows
                t.window(det, GAP)
            t.lines.append(f"w {GAP}")
    tests.append(t)
    t = Test("random")
    for seg in range(10):
        t.config(rand_cfg(rng) if seg % 3 else c0)
        n = int(rng.integers(1, 61))
        t.start(n)
        for _ in range(10):
            t.window(rng.random((n, 120)) < rng.uniform(0, 0.5), GAP)
        t.lines.append(f"w {GAP}")
    tests.append(t)
    t = Test("stim")
    t.config(c0)
    for base in sorted({k.split("_")[0] for k in windows_npz.files}):
        t.start(1500)
        ref = np.unpackbits(windows_npz[f"{base}_ref"], axis=1)[:, :120]
        for j in range(am.K_REF):
            t.window(ref[1500 * j:1500 * (j + 1)], 0)
        for kk in sorted(k for k in windows_npz.files if k.startswith(base + "_") and not k.endswith("_ref")):
            t.window(np.unpackbits(windows_npz[kk], axis=1)[:, :120], 0)
        t.lines.append(f"w {GAP}")
    tests.append(t)
    t = Test("max")
    t.config(((1 << 63) - 1, (1 << 31) - 1, -(1 << 31)))
    t.start(2000)
    for j in range(8):                                             # reference of empty windows, then full windows: largest rises
        t.window(np.zeros((2000, 120)) if j < 6 else np.ones((2000, 120)), GAP)
    t.lines.append(f"w {GAP}")
    t.config((-(1 << 63), -(1 << 31), (1 << 31) - 1))
    t.start(65535)
    for j in range(7):
        t.window(np.ones((65535, 120), np.uint8) if j < 6 else np.zeros((65535, 120), np.uint8), GAP)
    t.lines.append(f"w {GAP}")
    tests.append(t)
    t = Test("restart")
    t.config(c0)
    t.start(20)
    for _ in range(4):                                             # part of a reference, then a restart mid-window
        t.window(rng.random((20, 120)) < 0.2, GAP)
    half = am.beats_of((rng.random((20, 120)) < 0.2).astype(np.uint8))[:37]
    t.lines += [f"b {w:x} 0" for w in half]
    t.start(7)
    for _ in range(9):
        t.window(rng.random((7, 120)) < 0.2, GAP)
    t.lines.append(f"w {GAP}")
    tests.append(t)
    t = Test("overrun")
    t.config(c0)
    t.start(4)
    for _ in range(6):
        t.window(rng.random((4, 120)) < 0.2, 0, expect=False)
    t.lines.append(f"w {GAP}")
    tests.append(t)
    return tests


def run(t, sim, tmp):
    t0 = time.time()
    open(os.path.join(tmp, "stimulus.txt"), "w").write("\n".join(t.lines) + "\n")
    out = subprocess.run(["vvp", "-n", sim], cwd=tmp, check=True, capture_output=True, text=True).stdout
    rows = open(os.path.join(tmp, "response.txt")).read().strip().split("\n")
    tail = rows[-1].split()
    ov, clocks = int(tail[1]), int(tail[3])
    got = []
    sx = lambda h, bits: int(h, 16) - ((1 << bits) if int(h, 16) >> (bits - 1) else 0)
    for r in rows[:-1]:
        rf, F, T, dF, dT, S, ro = r.split()
        got.append((int(rf), int(F), sx(T, 40), sx(dF, 27), sx(dT, 44), sx(S, 80), int(ro)))
    if t.name == "overrun":    # windows of 4 shots end faster than one evaluation
        ok = ov == 1
        bad = 0 if ok else 1
    else:
        bad = sum(1 for g, e in zip(got, t.expect) if g != e) + abs(len(got) - len(t.expect))
        ok = bad == 0 and ov == 0 and "X on output" not in out
    res = dict(test=t.name, windows=t.windows, results=len(got), expected=len(t.expect), mismatches=bad, overrun=ov, clocks=clocks,
               readout_decisions=sum(e[6] for e in t.expect), seconds=round(time.time() - t0, 1), passed=ok)
    print(f"{t.name:8s} windows {t.windows:>4}  results {len(got):>4}/{len(t.expect):<4} mismatches {bad}  overrun {ov}  clocks {clocks:,}  "
          f"{'PASS' if ok else 'FAIL'}  ({res['seconds']} s)", flush=True)
    if not ok and t.name != "overrun":
        for g, e in list(zip(got, t.expect))[:200]:
            if g != e:
                print("   first mismatch: got", g, "expected", e)
                break
    return res


def main():
    global PAIRS
    ap = argparse.ArgumentParser()
    ap.add_argument("--config-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    md, js = os.path.join(a.out_dir, "attribution_rtl_validation.md"), os.path.join(a.out_dir, "attribution_rtl_validation.json")
    if (os.path.exists(md) or os.path.exists(js)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    PAIRS, _, _, _ = am.layout()
    cfg = json.load(open(os.path.join(a.config_dir, "attribution_config.json")))
    wins = np.load(os.path.join(a.config_dir, "attribution_test_windows.npz"))
    tests = build(cfg, wins, np.random.default_rng(11))
    with tempfile.TemporaryDirectory() as tmp:
        sim = os.path.join(tmp, "sim.vvp")
        subprocess.run(["iverilog", "-g2005", "-I", HERE, "-o", sim, os.path.join(HERE, "attribution.v"), os.path.join(HERE, "attribution_tb.v")],
                       check=True)
        results = [run(t, sim, tmp) for t in tests]
    ok = all(r["passed"] for r in results)
    iv = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    json.dump(dict(iverilog=iv, tests=results, all_pass=ok), open(js, "w"), indent=1)
    L = ["# Attribution RTL vs bit-exact model (rtl/attribution.v vs rtl/attribution_model.py)", "",
         f"RTL simulation with {iv}. Every window's reference flag, F, T, dF, dT, 80-bit score and decision compared. Simulation only.", "",
         "| test | windows | results / expected | mismatches | overrun flag | clocks | windows decided readout | result |", "|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['test']} | {r['windows']} | {r['results']} / {r['expected']} | {r['mismatches']} | {r['overrun']} | {r['clocks']:,} | "
                 f"{r['readout_decisions']} | {'pass' if r['passed'] else 'FAIL'} |")
    L += ["", "The overrun test sends windows shorter than one evaluation and passes when the overrun flag rises (its results are not compared)."]
    open(md, "w").write("\n".join(L) + "\n")
    print(f"wrote {md}; all pass: {ok}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
