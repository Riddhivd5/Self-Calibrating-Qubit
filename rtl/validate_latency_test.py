"""
validate_latency_test.py  --  the on-chip classifier latency test (rtl/latency_engine.v, rtl/latency_test_top.v), in simulation.

The engine offers a new IQ point to the classifier (rtl/discriminator.v) and the re-centring block (rtl/recentre.v) on every
clock (or on about three clocks in four) while the boundary is re-centred, and counts on chip: the clocks from each input to
its result (kept apart for points that entered while an update was running and for the others), results that are late or
early, decisions that differ from sign(aI+bQ+c) at the input's coefficients, coefficient changes outside upd_done, and
results that differ from a second classifier that keeps the first coefficients. The same engine runs on the board
(rtl/build_latency.tcl, rtl/latency_host.py), and the board's record is decoded and judged by the functions in this file.

Checks in simulation (Icarus Verilog):
  * point on every clock and random idle clocks: all counters clean, input-to-result 3 clocks in both classes;
  * control (one extra register behind the classifier outputs, switched on from the host) must be reported late (4 clocks);
  * planted faults, each of which must make the run fail: a classifier with one extra register stage, a classifier that
    inverts its decision;
  * the serial-port top level returns, byte for byte, the record of a direct engine run with the same settings.

Usage (repo root, needs numpy and iverilog):
    python rtl/validate_latency_test.py --make             write rtl/latency_points.mem and rtl/latency_cfg.vh
    python rtl/validate_latency_test.py --out-dir results/latency_test
Outputs: latency_test_sim.md, latency_test_sim.json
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

BATCH = 1500
ETA = 0.3
N_BOARD = 4194304
NSIM = 524288            # points per simulated run (a power of two)
NSMALL = 131072          # points for the serial-port comparison
FIELDS = ("points_in", "results_out", "wrong_result_timing", "timing_differs_from_frozen", "wrong_decisions", "updates",
          "coefficient_changes", "changes_outside_upd_done", "points_in_while_update_ran", "update_clocks_min",
          "update_clocks_max", "points_taken_by_recentring", "decisions_differing_from_frozen",
          "taken_while_busy_or_overflow", "latency_min_idle", "latency_max_idle", "points_idle", "latency_min_busy",
          "latency_max_busy", "points_busy", "results_without_input", "mode", "run_clocks")
SLOW = [  # fault: one more register on both classifier outputs
    ("module discriminator #(", "module discriminator_slow #("),
    ("    // ---- Stage 1: register inputs ----", "    reg valid_x, state_x;\n\n    // ---- Stage 1: register inputs ----"),
    ("            state_bit <= ~sum_comb[SUM_WIDTH-1]; // sum >= 0 -> state 1",
     "            state_x <= ~sum_comb[SUM_WIDTH-1]; state_bit <= state_x;"),
    ("            valid_out <= valid_s2;", "            valid_x <= valid_s2; valid_out <= valid_x;"),
]
INVERT = [  # fault: the decision is inverted
    ("module discriminator #(", "module discriminator_inv #("),
    ("            state_bit <= ~sum_comb[SUM_WIDTH-1]; // sum >= 0 -> state 1",
     "            state_bit <= sum_comb[SUM_WIDTH-1];"),
]
DROP = [  # fault: one result in a thousand is lost
    ("module discriminator #(", "module discriminator_drop #("),
    ("    // ---- Stage 1: register inputs ----", "    reg [9:0] dcnt = 0;\n\n    // ---- Stage 1: register inputs ----"),
    ("            valid_out <= valid_s2;", "            dcnt <= valid_s2 ? dcnt + 1'b1 : dcnt; valid_out <= valid_s2 && (dcnt != 10'd1000);"),
]


def decode(rec):
    """93-byte reply of the 'T' command -> dict of the 23 fields."""
    if len(rec) != 93 or rec[:1] != b"T":
        raise ValueError(f"not a latency record: {len(rec)} bytes, starts {rec[:1]!r}")
    return {k: int.from_bytes(rec[1 + 4 * i:5 + 4 * i], "little") for i, k in enumerate(FIELDS)}


def passed(r):
    """The run is clean: every check is zero, the updates ran during the test, and input-to-result is 3 clocks."""
    lat_ok = all(r[f"latency_min_{c}"] == r[f"latency_max_{c}"] == 3 for c, n in (("idle", r["points_idle"]), ("busy", r["points_busy"])) if n)
    return (r["points_in"] > 0 and r["points_in"] == r["results_out"] and r["updates"] > 0 and r["points_busy"] > 0
            and r["updates"] == r["coefficient_changes"] and r["decisions_differing_from_frozen"] > 0
            and r["points_in"] == r["points_idle"] + r["points_busy"] and r["results_without_input"] == 0
            and all(r[k] == 0 for k in ("wrong_result_timing", "timing_differs_from_frozen", "wrong_decisions",
                                        "changes_outside_upd_done", "taken_while_busy_or_overflow")) and lat_ok)


def caught(r):
    """A run with a late classifier is reported as such: late results counted, 4 clocks in every class that has points."""
    lat4 = all(r[f"latency_min_{c}"] == r[f"latency_max_{c}"] == 4 for c, n in (("idle", r["points_idle"]), ("busy", r["points_busy"])) if n)
    return r["wrong_result_timing"] > 0 and lat4 and r["points_in"] > 0


def make_files():
    """Points table (two Gaussian clouds, as in validate_classifier_latency.py) and the re-centring settings."""
    rng = np.random.default_rng(7)
    c0, c1, sig, share = np.array([-0.20, 0.02]), np.array([0.20, -0.03]), 0.09, 0.4
    s = rng.random(4096) < share
    p = np.where(s[:, None], c1, c0) + sig * rng.standard_normal((4096, 2))
    q = np.clip(np.round(p * 32768), -32768, 32767).astype(int)
    with open(os.path.join(HERE, "latency_points.mem"), "w", newline="\n") as f:
        for i, j in q:
            f.write(f"{((int(i) & 0xffff) << 16) | (int(j) & 0xffff):08x}\n")
    inv, L = rm.constants(sig * sig, share)
    cent = [int(round(x * (1 << 23))) for x in (*c0, *c1)]
    with open(os.path.join(HERE, "latency_cfg.vh"), "w", newline="\n") as f:
        f.write("// Settings loaded into the re-centring block by rtl/latency_engine.v. Written by rtl/validate_latency_test.py --make.\n")
        for name, v in zip(("C0I", "C0Q", "C1I", "C1Q"), cent):
            f.write(f"localparam signed [23:0] {name} = {v};\n")
        f.write(f"localparam [27:0] INV = {int(inv)};\nlocalparam signed [23:0] LP = {int(L)};\n"
                f"localparam [15:0] NB = {BATCH};\nlocalparam [15:0] ETA = {int(rm.eta_q16(ETA))};\n")
    print("wrote rtl/latency_points.mem and rtl/latency_cfg.vh")


def build(tmp, tb, top_src, nsim, extra=(), define=()):
    exe = os.path.join(tmp, os.path.basename(tb) + f".{nsim}.{abs(hash(tuple(extra) + tuple(define))) % 10**6}.vvp")
    src = [os.path.join(HERE, f) for f in (tb, "latency_engine.v", "discriminator.v", "recentre.v", *top_src)]
    subprocess.run(["iverilog", "-g2012", "-I", HERE, f"-DNSIM={nsim}", *define, "-o", exe, *src, *extra], check=True,
                   cwd=tmp)
    return exe


def run_engine(tmp, nsim, plus=(), extra=(), define=()):
    exe = build(tmp, "latency_engine_tb.v", (), nsim, extra, define)
    out = subprocess.run(["vvp", "-n", exe, *plus], capture_output=True, text=True, cwd=tmp).stdout
    line = [x for x in out.splitlines() if x.startswith("RESULT ")]
    if not line:
        sys.exit(f"no result line in simulator output:\n{out[-2000:]}")
    return dict(zip(FIELDS, map(int, line[0].split()[1:])))


def patched(tmp, name, edits):
    src = open(os.path.join(HERE, "discriminator.v")).read()
    for old, new in edits:
        if src.count(old) != 1:
            sys.exit(f"cannot build the planted fault: '{old}' not found exactly once in rtl/discriminator.v")
        src = src.replace(old, new)
    path = os.path.join(tmp, name)
    open(path, "w").write(src)
    return path


def run_top(tmp):
    exe = build(tmp, "latency_test_top_tb.v", ("latency_test_top.v", "uart.v"), NSMALL)
    out = subprocess.run(["vvp", "-n", exe], capture_output=True, text=True, cwd=tmp).stdout
    ping = [x for x in out.splitlines() if x.startswith("PING ")]
    rep = [x for x in out.splitlines() if x.startswith("REPLY ")]
    if not ping or not rep:
        sys.exit(f"serial test bench gave no answer:\n{out[-2000:]}")
    pf = ping[0].split()
    parts = rep[0].split()
    n = int(parts[1])
    return pf[1:] == ["2", "a5", "01"], n, bytes(int(x, 16) for x in parts[2:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--make", action="store_true", help="write rtl/latency_points.mem and rtl/latency_cfg.vh and stop")
    ap.add_argument("--out-dir", default=os.path.join("results", "latency_test"))
    a = ap.parse_args()
    if a.make:
        make_files()
        return
    tmp = tempfile.mkdtemp()
    for f in ("sigmoid_lut.mem", "latency_points.mem"):
        shutil.copy(os.path.join(HERE, f), tmp)
    res = {"point on every clock": run_engine(tmp, NSIM), "random idle clocks": run_engine(tmp, NSIM, ["+gaps"])}
    ctl = {"control, point on every clock": run_engine(tmp, NSIM, ["+control"]),
           "control, random idle clocks": run_engine(tmp, NSIM, ["+gaps", "+control"])}
    slow = patched(tmp, "slow.v", SLOW)
    inv = patched(tmp, "inv.v", INVERT)
    drop = patched(tmp, "drop.v", DROP)
    faults = {"classifier with one extra register stage": run_engine(tmp, NSIM, ["+gaps"], [slow], ["-DDUT=discriminator_slow"]),
              "classifier that inverts its decision": run_engine(tmp, NSIM, ["+gaps"], [inv], ["-DDUT=discriminator_inv"]),
              "classifier that loses one result in a thousand": run_engine(tmp, NSIM, ["+gaps"], [drop], ["-DDUT=discriminator_drop"])}
    ping_ok, n, rec = run_top(tmp)
    top_ok = False
    top = None
    if n == 93:
        top = decode(rec)
        direct = run_engine(tmp, NSMALL)
        top_ok = ping_ok and top == direct and passed(top)
    ok_runs = all(passed(r) for r in res.values())
    ok_ctl = all(caught(r) for r in ctl.values())
    ok_fault = all(not passed(r) for r in faults.values())
    rows = [("points offered", "points_in"), ("results returned", "results_out"), ("coefficient updates", "updates"),
            ("points that entered while an update was running", "points_busy"),
            ("input-to-result clocks, idle points (min / max)", None), ("input-to-result clocks, points during an update (min / max)", None),
            ("results with wrong timing", "wrong_result_timing"), ("timing differs from the frozen classifier", "timing_differs_from_frozen"),
            ("decisions other than sign(aI+bQ+c) at the input's coefficients", "wrong_decisions"),
            ("coefficient changes outside upd_done", "changes_outside_upd_done"),
            ("points taken while an update was computing, or overflow", "taken_while_busy_or_overflow"),
            ("decisions that differ from the frozen classifier", "decisions_differing_from_frozen"),
            ("points taken by the re-centring block", "points_taken_by_recentring")]

    def cell(r, k, t):
        if t.startswith("input-to-result clocks, idle"):
            return f"{r['latency_min_idle']} / {r['latency_max_idle']}" if r["points_idle"] else "-"
        if t.startswith("input-to-result clocks, points during"):
            return f"{r['latency_min_busy']} / {r['latency_max_busy']}" if r["points_busy"] else "-"
        return f"{r[k]:,}"
    L = ["# Classifier latency test (rtl/latency_engine.v), simulation", "",
         "rtl/latency_engine.v with rtl/discriminator.v and rtl/recentre.v, 100 MHz clock (Icarus Verilog), "
         f"{NSIM:,} points per run (the board runs {N_BOARD:,}), {BATCH} points per update, eta {ETA}. "
         "Written by rtl/validate_latency_test.py.", "", "## Clean runs", "",
         "| | " + " | ".join(res) + " |", "|---|" + "---|" * len(res)]
    L += [f"| {t} | " + " | ".join(cell(r, k, t) for r in res.values()) + " |" for t, k in rows]
    L += ["| update length (clocks) | " + " | ".join(f"{r['update_clocks_min']}-{r['update_clocks_max']}" for r in res.values()) + " |",
          "| result | " + " | ".join("pass" if passed(r) else "FAIL" for r in res.values()) + " |", "",
          "## Control: one extra register behind the classifier outputs (switched on at start)", "",
          "| | " + " | ".join(ctl) + " |", "|---|" + "---|" * len(ctl),
          "| results with wrong timing | " + " | ".join(f"{r['wrong_result_timing']:,}" for r in ctl.values()) + " |",
          "| input-to-result clocks, idle (min / max) | " + " | ".join(cell(r, None, 'input-to-result clocks, idle') for r in ctl.values()) + " |",
          "| input-to-result clocks, during an update (min / max) | " + " | ".join(cell(r, None, 'input-to-result clocks, points during') for r in ctl.values()) + " |",
          "| reported as late | " + " | ".join("yes" if caught(r) else "NO" for r in ctl.values()) + " |", "",
          "## Planted faults (random idle clocks); each must fail", "",
          "| fault | wrong timing | wrong decisions | result |", "|---|---|---|---|"]
    L += [f"| {k} | {r['wrong_result_timing']:,} | {r['wrong_decisions']:,} | {'caught' if not passed(r) else 'NOT CAUGHT'} |"
          for k, r in faults.items()]
    L += ["", "With a point on every clock the extra register shifts the whole stream, so the valid-pattern check only sees the "
          "first and last clock; the measured input-to-result clocks (4 instead of 3) are what show it."]
    L += ["", "## Serial-port top level (rtl/latency_test_top.v)", "",
          f"'P' answers A5 01: {'yes' if ping_ok else 'NO'}. 'T' returns {n} bytes (93 expected); decoded, they equal a direct "
          f"engine run with {NSMALL:,} points and pass: {'yes' if top_ok else 'NO'}.", "",
          f"All pass: {ok_runs and ok_ctl and ok_fault and top_ok}"]
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, "latency_test_sim.md"), "w", newline="\n").write("\n".join(L) + "\n")
    with open(os.path.join(a.out_dir, "latency_test_sim.json"), "w", newline="\n") as f:
        json.dump(dict(points_per_run=NSIM, batch=BATCH, eta=ETA, runs=res, control=ctl, faults=faults, serial_top=top,
                       serial_top_equals_engine=top_ok, all_pass=ok_runs and ok_ctl and ok_fault and top_ok), f, indent=1)
        f.write("\n")
    print("\n".join(L))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(0 if (ok_runs and ok_ctl and ok_fault and top_ok) else 1)


if __name__ == "__main__":
    main()
