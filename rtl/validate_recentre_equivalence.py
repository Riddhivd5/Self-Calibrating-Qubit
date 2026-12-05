"""
validate_recentre_equivalence.py  --  the re-centring block (rtl/recentre.v) against an earlier version, clock for clock.

The earlier version is rtl/recentre.v at commit c97f125 (the block that ran in the earlier board runs, before the area
reduction), read with git. Both are simulated side by side in Icarus Verilog on the same stimulus and every output is
compared on every clock:
  * rtl/recentre_equiv_tb.v    random stimulus, 3,000,000 clocks
  * rtl/recentre_extreme_tb.v  worst-case stimulus (full-scale centroid corners and corner-plus-zero layouts, saturating
                               gain, 65535-point batches of identical full-scale points), 20 configurations x 2 batches
Sensitivity: the worst-case test must FAIL for three versions of the new block that are one bit narrower where the area
reduction narrowed it (per-point sums 43 instead of 44 bits, squared sum 48 instead of 49, divider denominator 27 instead
of 28), which shows that it reaches the full range of each narrowed sum.

Usage (repo root, needs git and iverilog): python rtl/validate_recentre_equivalence.py --out-dir results/recentre_equivalence
Outputs: recentre_equivalence.md, recentre_equivalence.json
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

REF_COMMIT = "c97f125"
NARROW = [
    ("per-point sums 43 bits", "reg signed [43:0] XI1, XQ1;", "reg signed [42:0] XI1, XQ1;"),
    ("squared sum 48 bits", "reg signed [48:0]  sqacc;", "reg signed [47:0]  sqacc;"),
    ("denominator 27 bits", "localparam DENW = 28;", "localparam DENW = 27;"),
]
LINE = re.compile(r"cycles (\d+) mismatching cycles (\d+) updates (\d+) points (\d+) overflow-cycles (\d+)")


def sim(tmp, tb, dut, tag, stop=False):
    exe = os.path.join(tmp, tag + ".vvp")
    subprocess.run(["iverilog", "-g2005", "-o", exe, tb, os.path.join(tmp, "ref.v"), dut], check=True)
    t0 = time.time()
    cmd = ["vvp", "-n", exe] + (["+stop"] if stop else [])
    out = subprocess.run(cmd, capture_output=True, text=True, cwd=tmp).stdout
    m = LINE.search(out)
    if not m:
        sys.exit(f"{tag}: no summary line in simulator output:\n{out[-2000:]}")
    c, bad, upd, pts, ovf = map(int, m.groups())
    return dict(clocks=c, mismatching_clocks=bad, updates=upd, points=pts, overflow_clocks=ovf, seconds=round(time.time() - t0, 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "recentre_equivalence"))
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rtl = os.path.join(root, "rtl")
    tmp = tempfile.mkdtemp()
    ref = subprocess.run(["git", "show", f"{REF_COMMIT}:rtl/recentre.v"], capture_output=True, text=True, cwd=root, check=True).stdout
    open(os.path.join(tmp, "ref.v"), "w").write(ref.replace("module recentre ", "module recentre_ref ", 1))
    shutil.copy(os.path.join(rtl, "sigmoid_lut.mem"), tmp)
    new = os.path.join(rtl, "recentre.v")
    res = {"random": sim(tmp, os.path.join(rtl, "recentre_equiv_tb.v"), new, "random"),
           "worst_case": sim(tmp, os.path.join(rtl, "recentre_extreme_tb.v"), new, "worst")}
    src = open(new).read()
    sens = {}
    for name, a_txt, b_txt in NARROW:
        if src.count(a_txt) != 1:
            sys.exit(f"cannot build the narrowed version '{name}': '{a_txt}' not found exactly once in rtl/recentre.v")
        p = os.path.join(tmp, "narrow.v")
        open(p, "w").write(src.replace(a_txt, b_txt))
        sens[name] = sim(tmp, os.path.join(rtl, "recentre_extreme_tb.v"), p, "narrow", stop=True)
    ok_eq = all(r["mismatching_clocks"] == 0 for r in res.values())
    ok_sens = all(r["mismatching_clocks"] > 0 for r in sens.values())
    os.makedirs(a.out_dir, exist_ok=True)
    L = ["# Re-centring block: clock-for-clock equivalence with the earlier version", "",
         f"Reference: rtl/recentre.v at commit {REF_COMMIT}. Every output compared on every clock (Icarus Verilog).", "",
         "| test | clocks | mismatching clocks | updates | points accepted | overflow clocks | result |", "|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        L.append(f"| {k.replace('_', ' ')} | {r['clocks']:,} | {r['mismatching_clocks']} | {r['updates']:,} | {r['points']:,} | {r['overflow_clocks']:,} | "
                 f"{'pass' if r['mismatching_clocks'] == 0 else 'FAIL'} |")
    L += ["", "Sensitivity of the worst-case test (each one-bit-narrower version must mismatch):", "",
          "| narrowed version | first mismatch at clock | result |", "|---|---|---|"]
    for k, r in sens.items():
        L.append(f"| {k} | {r['clocks']:,} | {'caught' if r['mismatching_clocks'] > 0 else 'NOT CAUGHT'} |")
    L += ["", f"All pass: {ok_eq and ok_sens}"]
    open(os.path.join(a.out_dir, "recentre_equivalence.md"), "w").write("\n".join(L) + "\n")
    json.dump(dict(reference_commit=REF_COMMIT, tests=res, sensitivity=sens, all_pass=ok_eq and ok_sens),
              open(os.path.join(a.out_dir, "recentre_equivalence.json"), "w"), indent=1)
    print("\n".join(L))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if ok_eq and ok_sens else 1)


if __name__ == "__main__":
    main()
