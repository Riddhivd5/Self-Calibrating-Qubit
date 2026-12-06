"""
latency_host.py -- host side of the classifier latency test on the Arty A7-100T (rtl/latency_test_top.v, rtl/latency_engine.v).

Program the board with build/latency_test_100mhz/latency_test_top.bit (rtl/build_latency.tcl, rtl/program.tcl) first. This is a
separate bitstream from the closed-loop one (rtl/board_top.v); the closed-loop results are not affected.

The board offers a new IQ point to the classifier and the re-centring block on every clock (or on about three clocks in four)
while the boundary is re-centred, and counts on chip the clocks from each input to its result, separately for points that
entered while an update was running and for the others, together with every check listed in rtl/latency_engine.v. This script
starts the runs, reads the 93-byte records, judges them (rtl/validate_latency_test.py: passed / caught) and writes
results/board_latency/board_latency.{json,md}.

Runs (each repeated --repeats times): point on every clock | random idle clocks | the same two with the control switched on
(one extra register behind the classifier outputs: these must be reported late).

  python latency_host.py --out-dir results/board_latency [--port PORT] [--repeats 3] [--bit build/latency_test_100mhz/latency_test_top.bit]
  python latency_host.py --out-dir /tmp/rehearsal --sim      no board: the Verilog engine is simulated (Icarus), to rehearse

Run from the repo root. Needs numpy, pyserial (not needed with --sim) and, for --sim, iverilog.
"""
import argparse
import hashlib
import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "rtl"))
sys.path.insert(0, HERE)
import validate_latency_test as vl

MODES = [(0, "point on every clock", False), (1, "random idle clocks", False),
         (2, "control, point on every clock", True), (3, "control, random idle clocks", True)]


def encode(r):
    """Inverse of vl.decode, to rehearse the host without a board."""
    return b"T" + b"".join(int(r[k]).to_bytes(4, "little") for k in vl.FIELDS)


class SimLink:
    port = "simulation (Icarus)"

    def __init__(self):
        import shutil
        import tempfile
        self.tmp = tempfile.mkdtemp()
        for f in ("sigmoid_lut.mem", "latency_points.mem"):
            shutil.copy(os.path.join(HERE, "rtl", f), self.tmp)
        self.cache = {}

    def exchange(self, msg, n):
        if msg == b"P":
            return b"\xa5\x01"[:n]
        if msg[:1] == b"T":
            mode = msg[1]
            plus = (["+gaps"] if mode & 1 else []) + (["+control"] if mode & 2 else [])
            r = vl.run_engine(self.tmp, vl.NSMALL, plus)
            return encode(r)[:n]
        return b"\xee"

    def close(self):
        pass


def get_link(a):
    if a.sim:
        return SimLink()
    import board_host as bh
    if a.port:
        link = bh.SerialLink(a.port)
        if link.exchange(b"P", 2) != b"\xa5\x01":
            sys.exit(f"{a.port} does not answer 'P' with A5 01: wrong port, or the board is not programmed")
        return link
    link = bh.find_board()
    if link is None:
        sys.exit("no board found (python board_host.py find lists the serial ports)")
    return link


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--port", default=None)
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--bit", default=None, help="the bitstream that was loaded; its SHA-256 is recorded")
    a = ap.parse_args()
    link = get_link(a)
    print(f"link: {link.port}")
    runs = []
    ok = True
    for rep in range(1, a.repeats + 1):
        for mode, name, is_control in MODES:
            t0 = time.time()
            rec = link.exchange(b"T" + bytes([mode]), 93)
            if rec == b"\xee":
                sys.exit("the board answered 'T' with EE: it is not running the latency test bitstream. "
                         "Program build/latency_test_100mhz/latency_test_top.bit and try again.")
            try:
                r = vl.decode(rec)
            except ValueError as e:
                print(f"repeat {rep} {name}: {e}")
                runs.append(dict(repeat=rep, mode=mode, name=name, error=str(e)))
                ok = False
                continue
            good = vl.caught(r) if is_control else vl.passed(r)
            ok &= good
            runs.append(dict(repeat=rep, mode=mode, name=name, control=is_control, ok=good, seconds=round(time.time() - t0, 2),
                             record=r))
            lat = f"idle {r['latency_min_idle']}-{r['latency_max_idle']}, during update {r['latency_min_busy']}-{r['latency_max_busy']}"
            print(f"repeat {rep} {name}: {'ok' if good else 'FAIL'}  points {r['points_in']:,}  updates {r['updates']}  "
                  f"clocks to result: {lat}  wrong timing {r['wrong_result_timing']:,}  wrong decisions {r['wrong_decisions']:,}")
    link.close()
    bit_sha = None
    if a.bit and os.path.exists(a.bit):
        bit_sha = hashlib.sha256(open(a.bit, "rb").read()).hexdigest()

    # summary
    def rows(sel):
        return [x for x in runs if "record" in x and x["control"] == sel]
    clean, ctl = rows(False), rows(True)
    agg = {}
    for name in ("point on every clock", "random idle clocks"):
        rs = [x["record"] for x in clean if x["name"] == name]
        if rs:
            agg[name] = dict(
                runs=len(rs), points=sum(r["points_in"] for r in rs), results=sum(r["results_out"] for r in rs),
                updates=sum(r["updates"] for r in rs), points_during_update=sum(r["points_busy"] for r in rs),
                latency_idle=(min(r["latency_min_idle"] for r in rs), max(r["latency_max_idle"] for r in rs)),
                latency_during_update=(min(r["latency_min_busy"] for r in rs), max(r["latency_max_busy"] for r in rs)),
                wrong_timing=sum(r["wrong_result_timing"] for r in rs), wrong_decisions=sum(r["wrong_decisions"] for r in rs),
                changes_outside_upd_done=sum(r["changes_outside_upd_done"] for r in rs),
                taken_while_busy_or_overflow=sum(r["taken_while_busy_or_overflow"] for r in rs),
                differs_from_frozen_timing=sum(r["timing_differs_from_frozen"] for r in rs),
                update_clocks=(min(r["update_clocks_min"] for r in rs), max(r["update_clocks_max"] for r in rs)),
                run_clocks=(min(r["run_clocks"] for r in rs), max(r["run_clocks"] for r in rs)))
    L = ["# Classifier latency on the board", "",
         f"rtl/latency_test_top.v on an Arty A7-100T (100 MHz), {len(runs) // len(MODES)} repeats of each run; "
         "judged by rtl/validate_latency_test.py. Written by latency_host.py.", "",
         "| | " + " | ".join(agg) + " |", "|---|" + "---|" * len(agg)]
    for label, key, fmt in [("runs", "runs", "{}"), ("points offered", "points", "{:,}"), ("results returned", "results", "{:,}"),
                            ("coefficient updates", "updates", "{:,}"), ("points that entered while an update was running", "points_during_update", "{:,}"),
                            ("clocks from input to result, idle points (min-max)", "latency_idle", "{}-{}"),
                            ("clocks from input to result, points during an update (min-max)", "latency_during_update", "{}-{}"),
                            ("results with wrong timing", "wrong_timing", "{:,}"), ("timing differs from the frozen classifier", "differs_from_frozen_timing", "{:,}"),
                            ("wrong decisions", "wrong_decisions", "{:,}"), ("coefficient changes outside upd_done", "changes_outside_upd_done", "{:,}"),
                            ("points taken while an update was computing, or overflow", "taken_while_busy_or_overflow", "{:,}"),
                            ("update length (clocks)", "update_clocks", "{}-{}")]:
        cells = []
        for v in agg.values():
            x = v[key]
            cells.append(fmt.format(*x) if isinstance(x, tuple) else fmt.format(x))
        L.append(f"| {label} | " + " | ".join(cells) + " |")
    L += ["", "Control (one extra register behind the classifier outputs, switched on from the host):", "",
          "| run | clocks from input to result, idle | clocks during an update | results with wrong timing | reported as late |",
          "|---|---|---|---|---|"]
    for x in ctl:
        r = x["record"]
        L.append(f"| {x['name']} (repeat {x['repeat']}) | {r['latency_min_idle']}-{r['latency_max_idle']} | "
                 f"{r['latency_min_busy']}-{r['latency_max_busy']} | {r['wrong_result_timing']:,} | {'yes' if x['ok'] else 'NO'} |")
    L += ["", f"All pass: {ok}", ""]
    os.makedirs(a.out_dir, exist_ok=True)
    open(os.path.join(a.out_dir, "board_latency.md"), "w", newline="\n").write("\n".join(L))
    with open(os.path.join(a.out_dir, "board_latency.json"), "w", newline="\n") as f:
        json.dump(dict(link=link.port, host=platform.platform(), bitstream_sha256=bit_sha, points_per_run_board=vl.N_BOARD,
                       summary=agg, runs=runs, all_pass=ok), f, indent=1)
        f.write("\n")
    print("\n".join(L))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
