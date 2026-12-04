"""
validate_board.py -- whole-design RTL simulation of rtl/board_top.v through its serial pins (Icarus Verilog). Every reply byte is
compared with rtl/board_model.py (timing fields of the record excepted).

  loop       closed loop on drifting simulated IQ data with Stim syndromes (d = 5): each step the board classifies readout
             points, the host turns the board's own decisions into detection events, the monitor checks them and the board
             updates its boundary from unlabelled points. Run gated, always fast, and frozen with a periodic reload.
  protocol   ping, unknown and illegal commands, odd point counts, updates split across commands, logit overflow, dropped
             (timed-out) commands followed by recovery
  baud       the same at the real divisor (100 clocks per bit) with the host bit time 2% short and 2% long

Usage (repo root):  python rtl/validate_board.py --out-dir results/<new folder>
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import board_model as bm
import recentre_model as rm
from adaptive_boundary import classify
from adaptive_boundary_v5 import make_data
from drift_framework import build_circuit
from iq_fixedpoint import quantize

SOURCES = ["board_top.v", "uart.v", "recentre.v", "fire_rate_detector.v", "discriminator.v", "attribution.v", "board_top_tb.v"]
ATTR_CFG = os.path.join(os.path.dirname(HERE), "results", "attribution_fixed_point", "attribution_config.json")


def attr_config(shots):
    """Trained attribution configuration, integer coefficients for windows of `shots` shots."""
    import attribution_model as am
    c = json.load(open(ATTR_CFG))
    f = c["float_classifier"]
    coef, _ = am.quantize_classifier(f["w"], f["b"], f["mean"], f["scale"], shots, c["s"])
    return c["M"], coef


class Session:
    def __init__(self):
        self.m = bm.BoardModel()
        self.cmds = []          # (bytes sent, expected reply, idle clocks, label)

    def do(self, msg, label=""):
        reply = self.m.handle(msg)
        self.cmds.append((msg, reply, 0, label or msg[:1].decode()))
        return reply

    def drop(self, partial, idle=6000):
        """Send an incomplete command and wait past the board's timeout."""
        self.m.timeout()
        self.cmds.append((partial, b"", idle, "dropped"))


def run(name, s, tmp, clks=20, host_ns=200):
    t0 = time.time()
    sim = os.path.join(tmp, f"sim_{clks}_{host_ns}.vvp")
    subprocess.run(["iverilog", "-g2005", "-o", sim, f"-Pboard_top_tb.CLKS_PER_BIT={clks}", f"-Pboard_top_tb.HOST_BIT_NS={host_ns}",
                    f"-Pboard_top_tb.TIMEOUT={200 * clks}", "-I", HERE, *[os.path.join(HERE, f) for f in SOURCES]], check=True)
    with open(os.path.join(tmp, "stimulus.txt"), "w") as fh:
        for msg, reply, idle, _ in s.cmds:
            idle = max(idle, 300 * clks) if not reply else idle
            fh.write(f"{len(msg)} {len(reply)} {idle} " + " ".join(f"{b:02x}" for b in msg) + "\n")
    out = subprocess.run(["vvp", "-n", sim], cwd=tmp, check=True, capture_output=True, text=True).stdout
    rows = open(os.path.join(tmp, "response.txt")).read().strip().split("\n")
    bad, nbytes, first = 0, 0, None
    timing = []
    for k, ((msg, reply, _, label), row) in enumerate(zip(s.cmds, rows)):
        tok = row.split()[:-1]
        try:
            got = bytes(int(x, 16) for x in tok)
        except ValueError:
            got = None
        if got is not None and msg[:1] == b"R" and len(got) == bm.RECORD_LEN:
            rec = bm.parse_record(got)
            timing.append((rec["update_clocks"], rec["timestamp"]))
            got = bytes(0 if j in bm.TIMING_BYTES else b for j, b in enumerate(got))
        nbytes += len(reply)
        if got != reply:
            bad += 1
            first = first or f"command {k} ({label}): expected {reply.hex()[:100]} got {row[:200]}"
    framing = out.count("framing error")
    stamps = [t for _, t in timing]
    res = dict(test=name, clks_per_bit=clks, host_bit_ns=host_ns, commands=len(s.cmds), commands_answered=len(rows),
               bytes_sent=sum(len(c[0]) for c in s.cmds), reply_bytes=nbytes, wrong_replies=bad, framing_errors=framing,
               max_update_clocks=max((u for u, _ in timing), default=0), seconds=round(time.time() - t0, 1))
    res["pass"] = bad == 0 and framing == 0 and len(rows) == len(s.cmds) and stamps == sorted(stamps)
    print(f"{name:14s} commands {len(rows):>4}/{len(s.cmds):<4} sent {res['bytes_sent']:>8,} B  replies {nbytes:>6,} B  "
          f"wrong {bad}  framing {framing}  {'PASS' if res['pass'] else 'FAIL'}  ({res['seconds']} s)", flush=True)
    if first:
        print("   first problem:", first)
    return res


def loop_session(mode, steps=15, shots=30, n_cls=240, n_upd=240, seed=200):
    """Closed loop. mode: gated | fast | periodic. Returns the session and a per-step log taken from the model's replies."""
    d = make_data("q0", 4.0, seed)
    f0, f1, sig2 = d["f0"] / 4, d["f1"] / 4, d["sig2"] / 16
    pi = float(np.clip(classify(d["steps"][0]["unl"][0.3] / 4, f0, f1).mean(), 0.02, 0.98))
    inv, prior = rm.constants(sig2, pi)
    eq, ea, gated = {"gated": (0.3, 0.9, True), "fast": (0.9, 0.9, False), "periodic": (0.0, 0.0, False)}[mode]
    config = lambda c0, c1: bm.cmd_config(rm.centroid_to_fix(c0), rm.centroid_to_fix(c1), inv, prior, rm.eta_q16(eq),
                                          rm.eta_q16(ea), gated, n_upd)
    circ = build_circuit(5, p_readout=0.0, p_phys=0.001)
    m2d = circ.compile_m2d_converter()
    smp = circ.compile_sampler(seed=seed)
    rng = np.random.default_rng(seed)
    beats = shots * 120 // bm.LANES
    s = Session()
    s.do(bm.cmd_ping())
    for c in bm.attr_config_cmds(*attr_config(shots), shots):      # attribution over the same windows as the monitor
        s.do(c)
    s.do(config(f0, f1)); s.do(bm.cmd_det_start(beats)); s.do(bm.cmd_read())
    log = []

    def window(step):
        """Board classifies prepared-state points; its decisions set which syndrome outcomes are misread."""
        pools = [step["pool0"][:n_cls // 2] / 4, step["pool1"][:n_cls // 2] / 4]
        pts = np.r_[pools[0], pools[1]]
        bits = bm.unpack_decisions(s.do(bm.cmd_classify(quantize(pts.real), quantize(pts.imag))), len(pts))
        mis0, mis1 = bits[:n_cls // 2] == 1, bits[n_cls // 2:] == 0
        true = smp.sample(shots)
        idx = rng.integers(0, n_cls // 2, true.shape)
        meas = true ^ np.where(true, mis1[idx], mis0[idx])
        det = m2d.convert(measurements=meas, separate_observables=False)
        st = s.do(bm.cmd_det_data(bm.pack_events(det.reshape(-1))))[0]
        return float(np.r_[mis0, mis1].mean()), st

    for _ in range(6):                                          # reference windows, straight after calibration
        window(d["steps"][0])
    for k, step in enumerate(d["steps"][::len(d["steps"]) // steps][:steps]):
        err, st = window(step)
        if mode == "periodic" and k and k % 6 == 0:             # labelled recalibration: host reloads the centroids
            cal, lab = step["cal"]
            s.do(config(cal[lab == 0].mean() / 4, cal[lab == 1].mean() / 4))
        unl = step["unl"][0.3][:n_upd] / 4
        s.do(bm.cmd_update(quantize(unl.real), quantize(unl.imag)))
        r = bm.parse_record(s.do(bm.cmd_read()))
        log.append(dict(t=float(step["t"]), misassign=err, alarm=st >> 4 & 1, eta=r["eta_used"], count=r["win_count"]))
    return s, log


def protocol_session(rng):
    s = Session()
    rnd = lambda n: rng.integers(-32768, 32768, n)
    fx = lambda x: int(round(x * (1 << 23)))
    inv, prior = rm.constants(0.01, 0.3)
    good = lambda nb=20, gated=False: bm.cmd_config((fx(-0.3), fx(0.02)), (fx(0.3), fx(-0.01)), inv, prior, 40000, 60000, gated, nb)
    s.do(bm.cmd_ping()); s.do(bm.cmd_read()); s.do(b"x"); s.do(b"\x00")
    s.do(bm.cmd_classify(rnd(5), rnd(5)))                       # before configuration
    s.do(bm.cmd_update(rnd(7), rnd(7))); s.do(bm.cmd_read())
    s.do(good(0)); s.do(good()); s.do(bm.cmd_read())
    s.do(bm.cmd_det_start(128)); s.do(bm.cmd_det_start(699051)); s.do(b"D\x00\x00\x00"); s.do(b"M\x00\x00"); s.do(b"U\x00\x00")
    for n in (1, 2, 7, 8, 9, 15, 16, 17, 63, 200):
        s.do(bm.cmd_classify(rnd(n), rnd(n)))
    for n in (1, 18, 1, 19, 1, 40, 45, 3):                      # batches of 20 split across and inside commands
        s.do(bm.cmd_update(rnd(n) // 2, rnd(n) // 4)); s.do(bm.cmd_read())
    # monitor: reference, then windows around the threshold, delivered in uneven pieces; gated eta follows the alarm
    # attribution: random configuration (signs, extreme values), windows of 26 shots = one monitor window of 130 beats
    M = rng.integers(0, 4096, 24)
    coef = (int(rng.integers(-(1 << 62), 1 << 62)) >> 20, *(int(rng.integers(-(1 << 31), 1 << 31)) for _ in range(3)))
    for c in bm.attr_config_cmds(M, coef, 26):
        s.do(c)
    s.do(bm.cmd_attr(29, 5)); s.do(bm.cmd_read())                # illegal address
    s.do(good(20, True)); s.do(bm.cmd_det_start(130))
    words = lambda dens, n: bm.pack_events((rng.random(n * 24) < dens).astype(np.uint8))
    for _ in range(6):
        s.do(bm.cmd_det_data(words(0.05, 130))); s.do(bm.cmd_read())
    for dens in (0.05, 0.12, 0.05, 0.2, 0.051):
        w = words(dens, 130)
        for part in (w[:1], w[1:77], w[77:]):
            s.do(bm.cmd_det_data(part))
        s.do(bm.cmd_read())
        s.do(bm.cmd_update(rnd(20) // 2, rnd(20) // 4)); s.do(bm.cmd_read())
    s.do(bm.cmd_attr(28, 7))                                    # attribution windows of 7 shots: not aligned with the monitor's
    s.do(bm.cmd_det_start(129)); s.do(bm.cmd_read())            # new reference clears the alarm
    s.do(bm.cmd_det_data(words(0.3, 129))); s.do(bm.cmd_update(rnd(20), rnd(20))); s.do(bm.cmd_read())
    # overflow of the logit coefficients, then recovery
    s.do(bm.cmd_config((fx(-0.3), 0), (fx(0.3), 0), (1 << 28) - 1, 0, 40000, 40000, False, 10)); s.do(bm.cmd_read())
    s.do(bm.cmd_update(rnd(25), rnd(25))); s.do(bm.cmd_read()); s.do(good()); s.do(bm.cmd_read())
    # dropped commands: cut in the arguments, in a point, and in a beat
    s.drop(good()[:9]); s.do(bm.cmd_ping()); s.do(bm.cmd_read())
    s.do(good()); s.drop(bm.cmd_classify(rnd(10), rnd(10))[:3 + 4 * 3 + 1]); s.do(good()); s.do(bm.cmd_classify(rnd(11), rnd(11)))
    s.drop(bm.cmd_update(rnd(5), rnd(5))[:3 + 2]); s.do(good()); s.do(bm.cmd_update(rnd(20), rnd(20))); s.do(bm.cmd_read())
    s.drop(bm.cmd_det_data(words(0.1, 5))[:4 + 4]); s.do(good()); s.do(bm.cmd_det_start(130))
    for _ in range(7):
        s.do(bm.cmd_det_data(words(0.05, 130)))
    s.do(bm.cmd_read())
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out_md, out_js = os.path.join(a.out_dir, "board_validation.md"), os.path.join(a.out_dir, "board_validation.json")
    if (os.path.exists(out_md) or os.path.exists(out_js)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    results, loops = [], {}
    jobs = [("protocol", protocol_session(np.random.default_rng(7)), {})]
    for mode in ("gated", "fast", "periodic"):
        sess, loops[mode] = loop_session(mode)
        jobs.append((f"loop-{mode}", sess, {}))
    for ns, tag in ((1000, "exact"), (980, "2% fast"), (1020, "2% slow")):
        sess, _ = loop_session("gated", steps=2, n_cls=80, n_upd=60)
        jobs.append((f"baud {tag}", sess, dict(clks=100, host_ns=ns)))
    with tempfile.TemporaryDirectory() as tmp:                  # one folder per test, so they can run side by side
        def one(k):
            d = os.path.join(tmp, str(k))
            os.makedirs(d)
            shutil.copy(os.path.join(HERE, "sigmoid_lut.mem"), d)
            name, sess, kw = jobs[k]
            return run(name, sess, d, **kw)
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as pool:
            results = list(pool.map(one, range(len(jobs))))
    ok = all(r["pass"] for r in results)
    iv = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    json.dump(dict(iverilog=iv, tests=results, loops=loops, all_pass=ok), open(out_js, "w"), indent=1)
    L = ["# Whole-design RTL simulation (rtl/board_top.v)", "",
         f"RTL simulation with {iv}, driven only through the serial pins. Every reply byte is compared with rtl/board_model.py "
         "(the two timing fields of the status record excepted). Simulation only: not run on the board, no timing closure.", "",
         "| test | clocks per bit / host bit (ns) | commands | bytes sent | reply bytes | wrong replies | framing errors | result |",
         "|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['test']} | {r['clks_per_bit']} / {r['host_bit_ns']} | {r['commands']} | {r['bytes_sent']:,} | {r['reply_bytes']:,} | "
                 f"{r['wrong_replies']} | {r['framing_errors']} | {'pass' if r['pass'] else 'FAIL'} |")
    L += ["", f"Longest load or update measured by the design: {max(r['max_update_clocks'] for r in results)} clocks.", "",
          "## Closed-loop sessions (functional check only: 30 shots per window, too few for an error-rate result)", "",
          "| mode | mean misassignment of the board's decisions (%) | alarmed steps |", "|---|---|---|"]
    for m, log in loops.items():
        name = "periodic (labelled reload every 6 steps)" if m == "periodic" else m
        L.append(f"| {name} | {100 * np.mean([x['misassign'] for x in log]):.2f} | {sum(x['alarm'] for x in log)} / {len(log)} |")
    open(out_md, "w").write("\n".join(L) + "\n")
    print(f"\nwrote {out_md} and {out_js}; all pass: {ok}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
