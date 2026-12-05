"""
validate_classifier_latency.py  --  does on-line re-centring add latency to the readout (classification) path?

rtl/discriminator.v and rtl/recentre.v are simulated together (Icarus Verilog), wired as in rtl/board_top.v, with a new
IQ point offered to both at 100 MHz while the re-centring block takes batches and updates the coefficients. Test bench:
rtl/classifier_latency_tb.v. Checked on every clock:
  * each classification appears exactly 3 clock edges after its input, and at the same time as that of a second
    classifier that keeps the first coefficients;
  * each decision equals sign(a I + b Q + c) for the coefficients present when the point entered;
  * the three coefficients change only in the clock of the re-centring block's upd_done pulse.
Two input patterns: a point on every clock, and random idle clocks (about one in four).
Control: a classifier with one extra register stage must be reported as late.

The board (rtl/board_top.v) receives classify and update commands one after another over its serial port, so this
overlap is shown in simulation only.

Usage (repo root, needs numpy and iverilog): python rtl/validate_classifier_latency.py --out-dir results/classifier_latency
Outputs: classifier_latency.md, classifier_latency.json
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recentre_model as rm

N = 400000
BATCH = 1500
ETA = 0.3
KEYS = ("points_in", "results_out", "late_or_early_clocks", "differs_from_frozen_timing", "wrong_decisions", "updates",
        "coefficient_change_clocks", "changes_outside_upd_done", "points_classified_during_update", "update_clocks_min",
        "update_clocks_max", "points_taken_by_recentring", "decisions_differing_from_frozen", "overflow_or_taken_while_busy")
SLOW = [  # control: one more register on both classifier outputs
    ("module discriminator #(", "module discriminator_slow #("),
    ("    // ---- Stage 1: register inputs ----", "    reg valid_x, state_x;\n\n    // ---- Stage 1: register inputs ----"),
    ("            state_bit <= ~sum_comb[SUM_WIDTH-1]; // sum >= 0 -> state 1",
     "            state_x <= ~sum_comb[SUM_WIDTH-1]; state_bit <= state_x;"),
    ("            valid_out <= valid_s2;", "            valid_x <= valid_s2; valid_out <= valid_x;"),
]


def stimulus(tmp):
    """Two slowly drifting Gaussian clouds, so that the boundary keeps moving."""
    rng = np.random.default_rng(7)
    c0, c1, sig, share = np.array([-0.20, 0.02]), np.array([0.20, -0.03]), 0.09, 0.4
    s = rng.random(N) < share
    drift = np.linspace(0, 1, N)[:, None] * np.array([0.09, 0.05])
    p = np.where(s[:, None], c1, c0) + drift + sig * rng.standard_normal((N, 2))
    q = np.clip(np.round(p * 32768), -32768, 32767).astype(int)
    with open(os.path.join(tmp, "points.hex"), "w") as f:
        for i, j in q:
            f.write(f"{((int(i) & 0xffff) << 16) | (int(j) & 0xffff):08x}\n")
    inv, L = rm.constants(sig * sig, share)
    cent = [int(round(x * (1 << 23))) for x in (*c0, *c1)]
    with open(os.path.join(tmp, "cfg.vh"), "w") as f:
        for name, v in zip(("C0I", "C0Q", "C1I", "C1Q"), cent):
            f.write(f"localparam signed [23:0] {name} = {v};\n")
        f.write(f"localparam [27:0] INV = {int(inv)};\nlocalparam signed [23:0] LP = {int(L)};\n"
                f"localparam [15:0] NB = {BATCH};\nlocalparam [15:0] ETA = {int(rm.eta_q16(ETA))};\nlocalparam N = {N};\n")


def sim(tmp, tag, extra=(), define=(), plus=()):
    exe = os.path.join(tmp, tag + ".vvp")
    src = [os.path.join(HERE, f) for f in ("classifier_latency_tb.v", "discriminator.v", "recentre.v")]
    subprocess.run(["iverilog", "-g2012", "-I", tmp, *define, "-o", exe, *src, *extra], check=True)
    out = subprocess.run(["vvp", "-n", exe, *plus], capture_output=True, text=True, cwd=tmp).stdout
    line = [x for x in out.splitlines() if x.startswith("RESULT ")]
    if not line:
        sys.exit(f"{tag}: no result line in simulator output:\n{out[-2000:]}")
    return dict(zip(KEYS, map(int, line[0].split()[1:])))


def passed(r):
    return (r["points_in"] == r["results_out"] and r["updates"] > 0 and r["points_classified_during_update"] > 0
            and r["updates"] == r["coefficient_change_clocks"] and r["decisions_differing_from_frozen"] > 0
            and all(r[k] == 0 for k in ("late_or_early_clocks", "differs_from_frozen_timing", "wrong_decisions",
                                        "changes_outside_upd_done", "overflow_or_taken_while_busy")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "classifier_latency"))
    a = ap.parse_args()
    tmp = tempfile.mkdtemp()
    stimulus(tmp)
    shutil.copy(os.path.join(HERE, "sigmoid_lut.mem"), tmp)
    src = open(os.path.join(HERE, "discriminator.v")).read()
    for old, new in SLOW:
        if src.count(old) != 1:
            sys.exit(f"cannot build the control classifier: '{old}' not found exactly once in rtl/discriminator.v")
        src = src.replace(old, new)
    slow = os.path.join(tmp, "slow.v")
    open(slow, "w").write(src)
    res = {"point on every clock": sim(tmp, "full"), "random idle clocks": sim(tmp, "gaps", plus=["+gaps"])}
    ctl = sim(tmp, "control", extra=[slow], define=["-DDUT=discriminator_slow"], plus=["+gaps"])
    ok = all(passed(r) for r in res.values())
    caught = ctl["late_or_early_clocks"] > 0
    rows = [("points classified", "points_in"), ("results returned", "results_out"),
            ("coefficient updates", "updates"), ("points classified while an update was computing", "points_classified_during_update"),
            ("clocks with result timing other than 3 clocks", "late_or_early_clocks"),
            ("clocks with timing other than the frozen classifier's", "differs_from_frozen_timing"),
            ("decisions other than sign(aI+bQ+c) at the input's coefficients", "wrong_decisions"),
            ("coefficient changes outside upd_done", "changes_outside_upd_done"),
            ("decisions that differ from the frozen classifier", "decisions_differing_from_frozen"),
            ("points taken by the re-centring block", "points_taken_by_recentring")]
    full = res["point on every clock"]
    L = ["# Classifier latency while the boundary is re-centred", "",
         "Simulation of rtl/discriminator.v with rtl/recentre.v, wired as in rtl/board_top.v, 100 MHz clock "
         f"(Icarus Verilog). {BATCH} points per update, eta {ETA}. Written by rtl/validate_classifier_latency.py.", "",
         "| | " + " | ".join(res) + " |", "|---|" + "---|" * len(res)]
    L += [f"| {t} | " + " | ".join(f"{r[k]:,}" for r in res.values()) + " |" for t, k in rows]
    L += [f"| update length (clocks) | " + " | ".join(f"{r['update_clocks_min']}-{r['update_clocks_max']}" for r in res.values()) + " |",
          f"| result | " + " | ".join("pass" if passed(r) else "FAIL" for r in res.values()) + " |", "",
          f"Control (classifier with one extra register stage, random idle clocks): {ctl['late_or_early_clocks']:,} clocks with wrong "
          f"result timing, {'caught' if caught else 'NOT CAUGHT'}.", "",
          "- Classification takes 3 clocks (30 ns at 100 MHz) whether or not an update is running.",
          "- The re-centring block needs several clocks per point and accepts none while computing an update. With a point on every "
          f"clock it took {full['points_taken_by_recentring']:,} of {full['points_in']:,} "
          f"(1 in {full['points_in'] / full['points_taken_by_recentring']:.1f}). Points it does not take are still classified.",
          "- Simulation only: on the board the classify and update commands arrive one after another over the serial port.", "",
          f"All pass: {ok and caught}"]
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, "classifier_latency.md"), "w", newline="\n").write("\n".join(L) + "\n")
    with open(os.path.join(a.out_dir, "classifier_latency.json"), "w", newline="\n") as f:
        json.dump(dict(points_offered=N, batch=BATCH, eta=ETA, tests=res, control=ctl, all_pass=ok and caught), f, indent=1)
        f.write("\n")
    print("\n".join(L))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if ok and caught else 1)


if __name__ == "__main__":
    main()
