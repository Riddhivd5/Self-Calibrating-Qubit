"""
board_host.py -- host side of the board-in-the-loop runs on the Arty A7-100T (rtl/board_top.v, protocol in rtl/board_model.py).

The board classifies IQ points, runs the syndrome drift monitor and re-centres its boundary from unlabelled points. This
script sends it the data over the USB serial port (1 Mbaud), turns the board's own decisions into Stim syndromes, decodes them
with PyMatching and records the logical error rate, the alarms and the board's clock-cycle timestamps. Every reply is also
checked byte for byte against the bit-exact model (rtl/board_model.py); a mismatch is counted and reported, never hidden.

  python board_host.py find                      list serial ports and find the board
  python board_host.py check --out-dir DIR       press BTN0 when asked; then every protocol case and a short closed loop are
                                                 compared with the model (bit-exactness on the hardware)
  python board_host.py attribution --out-dir DIR
                                                 readout-vs-physical attribution on the board, calibrated against 6 reference
                                                 windows at two readout-error levels: Stim windows of every drift kind streamed
                                                 in, the board's decisions compared with the float classifier
  python board_host.py loop --scenario real_q1 --out-dir DIR
                                                 closed loop on one drift scenario: the arms are run one after another on the
                                                 board, and the same scenario is run in software (ler_comparison.run) for the
                                                 side-by-side table
Options: --port PORT (default: found automatically), --sim (no board: the model plays the board, to rehearse or test),
         loop: --arms, --seed-index, --steps, --no-software

Arms (board): frozen | periodic_12h | periodic_24h | periodic_48h (labelled reload by the host) | slow (eta 0.3) | fast (eta 0.9)
| gated (eta from adaptive_boundary_v5.csv, switched by the board's own alarm). Each step the window is measured at the
boundary from BEFORE that step's update (periodic arms: after that step's reload, as in ler_comparison), so the software counterparts are frozen, periodic_*, em_pi_lag, em_pi_fast_lag and
gated_v5_lag. The board's gated arm uses the measured window for its alarm; the software arm measures a separate alarm window.
Run from the repo root. Needs numpy, stim, pymatching, pyserial (not needed with --sim) and the packages of ler_comparison.py.
"""
import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "rtl"))
sys.path.insert(0, HERE)
import board_model as bm
import discriminator_model as dm
import recentre_model as rm
from iq_fixedpoint import quantize

BAUD = 1_000_000
DROP_WAIT = 0.8            # seconds; the board drops an incomplete command after 0.5 s
FTDI_VID = 0x0403


# ------------------------------------------------------------------ links: the real board over serial, or the model
class SerialLink:
    def __init__(self, port):
        import serial
        self.port = port
        self.s = serial.Serial(port, BAUD, timeout=0.05, write_timeout=10)
        time.sleep(0.1)
        self.s.reset_input_buffer()

    def exchange(self, msg, n):
        """Send msg and read exactly n reply bytes. Returns what arrived (shorter on timeout)."""
        self.s.reset_input_buffer()
        self.s.write(msg)
        deadline = time.time() + 1.0 + 12 * len(msg) / BAUD
        got = b""
        while len(got) < n and time.time() < deadline:
            got += self.s.read(n - len(got))
        return got

    def extra(self, wait=0.05):
        time.sleep(wait)
        return self.s.read(self.s.in_waiting or 0)

    def drop(self, partial):
        self.s.write(partial)
        time.sleep(DROP_WAIT)

    def close(self):
        self.s.close()


class SimLink:
    """The model plays the board (no hardware)."""

    port = "model"

    def __init__(self):
        self.m = bm.BoardModel()
        self.t0 = time.perf_counter()

    def exchange(self, msg, n):
        r = self.m.handle(msg)
        if msg[:1] == b"R":               # give the timestamp a 100 MHz count so the clock check works
            ts = int((time.perf_counter() - self.t0) * 100e6)
            r = r[:37] + bm.le(ts, 6) + r[43:]
        return r[:n]

    def extra(self, wait=0.0):
        return b""

    def drop(self, partial):
        self.m.timeout()

    def close(self):
        pass


def candidate_ports():
    from serial.tools import list_ports
    ports = list(list_ports.comports())
    ftdi = [p for p in ports if p.vid == FTDI_VID]
    # the Arty's FT2232 has two interfaces: 0 is JTAG, 1 is the UART (on Linux usually the higher ttyUSB number)
    ftdi.sort(key=lambda p: str(p.device), reverse=True)
    ftdi.sort(key=lambda p: not str(p.location or "").endswith(".1"))
    return ports, ftdi


def find_board(verbose=True):
    ports, ftdi = candidate_ports()
    if verbose:
        print("serial ports:")
        for p in ports:
            print(f"  {p.device:20s} {p.description}  vid={p.vid} pid={p.pid} location={p.location}")
    for p in ftdi:
        try:
            link = SerialLink(p.device)
        except Exception as e:
            print(f"  {p.device}: cannot open ({e})")
            continue
        r = link.exchange(b"P", 2)
        if r == b"\xa5\x01":
            if verbose:
                print(f"board found on {p.device}")
            return link
        link.close()
        if verbose:
            print(f"  {p.device}: no answer from the board ({r.hex() or 'nothing'})")
    return None


def open_link(a):
    if a.sim:
        return SimLink()
    if a.port:
        link = SerialLink(a.port)
        r = link.exchange(b"P", 2)
        if r != b"\xa5\x01":
            sys.exit(f"no board answer on {a.port} (got {r.hex() or 'nothing'}); is the bitstream loaded?")
        return link
    link = find_board(verbose=False)
    if link is None:
        find_board(verbose=True)
        sys.exit("board not found: check the USB cable, that the FPGA is programmed (LED0 blinks), or pass --port")
    return link


class Board:
    """Sends commands through a link and checks each reply against the bit-exact model."""

    def __init__(self, link):
        self.link = link
        self.m = bm.BoardModel()
        self.commands = self.mismatches = 0
        self.first_mismatches = []

    def do(self, msg, label=""):
        exp = self.m.handle(msg)
        got = self.link.exchange(msg, len(exp))
        self.commands += 1
        if not self.same(got, exp, msg):
            self.mismatches += 1
            if len(self.first_mismatches) < 5:
                self.first_mismatches.append(dict(command=label or msg[:1].decode(errors="replace"), expected=exp.hex(),
                                                  got=got.hex()))
        return got

    @staticmethod
    def same(got, exp, msg):
        if msg[:1] == b"R" and len(got) == len(exp) == bm.RECORD_LEN:
            mask = lambda r: bytes(0 if j in bm.TIMING_BYTES else b for j, b in enumerate(r))
            return mask(got) == mask(exp)
        return got == exp

    def record(self):
        r = self.do(bm.cmd_read())
        return bm.parse_record(r) if len(r) == bm.RECORD_LEN else None


def clock_mhz(link):
    """Board clock from its timestamp counter over about one second of wall time."""
    read = lambda: bm.parse_record(link.exchange(bm.cmd_read(), bm.RECORD_LEN))["timestamp"]
    t0, c0 = time.perf_counter(), read()
    time.sleep(1.0)
    t1, c1 = time.perf_counter(), read()
    return (c1 - c0) / (t1 - t0) / 1e6


# ------------------------------------------------------------------ check: bit-exactness on the hardware
def cmd_check(a):
    import validate_board as vb
    link = open_link(a)
    print(f"board on {link.port}")
    if not a.sim:
        input("Press the button BTN0 on the board once (this resets it), then press Enter here... ")
    sessions = [("protocol", vb.protocol_session(np.random.default_rng(7))), ("loop-gated", vb.loop_session("gated")[0])]
    out, ok = [], True
    model = bm.BoardModel()            # one model across both sessions: the board keeps its state between them
    for name, s in sessions:
        t0 = time.time()
        bad, first, extra = 0, [], 0
        for k, (msg, _, _, label) in enumerate(s.cmds):
            if label == "dropped":
                link.drop(msg)
                model.timeout()
                continue
            exp = model.handle(msg)
            got = link.exchange(msg, len(exp))
            x = link.extra(0.002)
            extra += len(x)
            if not Board.same(got, exp, msg) or x:
                bad += 1
                if len(first) < 3:
                    first.append(dict(command=k, label=label, expected=exp.hex()[:120], got=(got + x).hex()[:120]))
        res = dict(test=name, commands=len(s.cmds), bytes_sent=sum(len(c[0]) for c in s.cmds),
                   reply_bytes=sum(len(c[1]) for c in s.cmds), wrong_replies=bad, unexpected_bytes=extra,
                   first_problems=first, seconds=round(time.time() - t0, 1))
        res["pass"] = bad == 0
        ok &= res["pass"]
        out.append(res)
        print(f"{name:12s} commands {len(s.cmds):>4}  reply bytes {res['reply_bytes']:>6,}  wrong {bad}  "
              f"{'PASS' if res['pass'] else 'FAIL'}  ({res['seconds']} s)")
        for f in first:
            print("   ", f)
        if name == "protocol" and first and first[0]["command"] < 8 and not a.sim:
            print("    (a failure in the first commands usually means the board was not reset: press BTN0 and run check again)")
    mhz = clock_mhz(link)
    print(f"board clock measured from its timestamp: {mhz:.2f} MHz")
    link.close()
    if a.out_dir:
        os.makedirs(a.out_dir, exist_ok=True)
        info = dict(port=link.port, sim=a.sim, clock_mhz=round(mhz, 3), host=platform.platform(), python=sys.version.split()[0],
                    time=time.strftime("%Y-%m-%d %H:%M:%S"), git_commit=git_commit(), cmd=" ".join(sys.argv), tests=out, all_pass=ok)
        json.dump(info, open(os.path.join(a.out_dir, "board_check.json"), "w"), indent=1)
        L = ["# Board check: every reply of the board compared with rtl/board_model.py", "",
             ("Run against the model (--sim), not hardware." if a.sim else f"Arty A7-100T on {link.port}, board clock {mhz:.2f} MHz.")
             + " Timing fields of the status record are not compared.", "",
             "| test | commands | bytes sent | reply bytes | wrong replies | result |", "|---|---|---|---|---|---|"]
        for r in out:
            L.append(f"| {r['test']} | {r['commands']} | {r['bytes_sent']:,} | {r['reply_bytes']:,} | {r['wrong_replies']} | "
                     f"{'pass' if r['pass'] else 'FAIL'} |")
        open(os.path.join(a.out_dir, "board_check.md"), "w").write("\n".join(L) + "\n")
        print(f"wrote {a.out_dir}/board_check.md and board_check.json")
    print("ALL PASS" if ok else "SOME TESTS FAILED")
    return 0 if ok else 1


# ------------------------------------------------------------------ loop: closed loop on a drift scenario
ARM_SOFTWARE = {"frozen": "frozen", "periodic_12h": "periodic_12h", "periodic_24h": "periodic_24h", "periodic_48h": "periodic_48h",
                "slow": "em_pi_lag", "fast": "em_pi_fast_lag", "gated": "gated_v5_lag"}


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    except Exception:
        return ""


def scenario_args(a):
    return argparse.Namespace(data_dir=a.data_dir, n_unl=1500, shift_sigma=1.0, refit_strength=1.0, refit_hours=336.0,
                              refit_step=2.0, phys_ramp=3.0, strength=4.0, batch_sizes=[])


def data_scale(data, p1_at):
    """Power of two that brings every IQ value of the run inside +-0.95 (Q1.15 input range)."""
    n = len(data["steps"])
    m = 0.0
    for i, sd in enumerate(data["steps"]):
        for z in (sd["pool0"], sd["pool1"], sd["unl"][p1_at(i, n)], sd["ev"][0], sd["cal"][0]):
            m = max(m, float(np.abs(z.real).max()), float(np.abs(z.imag).max()))
    return 2.0 ** -np.ceil(np.log2(m / 0.95))


ATTR_CFG = os.path.join(HERE, "results", "attribution_fixed_point", "attribution_config.json")


def attr_config(shots):
    """Trained attribution configuration (rtl/validate_attribution_model.py), integer coefficients for `shots`-shot windows."""
    import attribution_model as am
    c = json.load(open(ATTR_CFG))
    f = c["float_classifier"]
    coef, _ = am.quantize_classifier(f["w"], f["b"], f["mean"], f["scale"], shots)
    am.check_ranges(shots, coef)
    return coef


def run_arm(board, arm, data, cfg, seed, hw0, hws, matcher, etas, n_steps, log, win):
    import adaptive_boundary_v5 as v5
    from adaptive_boundary import classify
    p1_at = cfg["p1"] if callable(cfg["p1"]) else (lambda i, n: cfg["p1"])
    n_all = len(data["steps"])
    s = data["scale"]
    q = lambda z: (quantize(z.real * s), quantize(z.imag * s))
    f0, f1 = data["f0"], data["f1"]
    pi = float(np.clip(classify(data["steps"][0]["unl"][p1_at(0, n_all)], f0, f1).mean(), 0.02, 0.98))
    inv, prior = rm.constants(data["sig2"] * s * s, pi)
    eq, ea, gated = {"frozen": (0, 0, False), "slow": (v5.ETA_FIXED, v5.ETA_FIXED, False), "fast": (v5.ETA_FAST, v5.ETA_FAST, False),
                     "gated": (etas[0], etas[1], True)}.get(arm, (0, 0, False))
    adaptive = arm in ("slow", "fast", "gated")
    period = float(arm.split("_")[1][:-1]) if arm.startswith("periodic") else None
    n_unl = len(data["steps"][0]["unl"][p1_at(0, n_all)])
    config = lambda c0, c1: bm.cmd_config(rm.centroid_to_fix(c0 * s), rm.centroid_to_fix(c1 * s), inv, prior, rm.eta_q16(eq),
                                          rm.eta_q16(ea), gated, n_unl)
    hw = hw0
    beats = win * hw0.circ.num_detectors // bm.LANES
    assert win * hw0.circ.num_detectors % bm.LANES == 0 and 128 < beats <= 699050, "--win out of range"

    def decisions(pts):
        i, qq = q(pts)
        return bm.unpack_decisions(board.do(bm.cmd_classify(i, qq)), len(pts))

    def measure(hw, sampler, rng, pool0, pool1):
        mis0 = decisions(pool0) == 1
        mis1 = decisions(pool1) == 0
        true = sampler.sample(win)
        idx = rng.integers(0, len(pool0), true.shape)
        flip = np.where(true, mis1[idx], mis0[idx])
        det, obs = hw.m2d.convert(measurements=true ^ flip, separate_observables=True)
        st = board.do(bm.cmd_det_data(bm.pack_events(det.reshape(-1))))
        return det, obs[:, 0], float(flip.mean()), (st[0] if st else 0)

    # 'S' then 'C' first, so that no reply depends on earlier commands (a previous arm, check or attribution run);
    # then the attribution settings, then 'S' again to start the monitor and the attribution with them
    board.do(bm.cmd_det_start(beats), "S")
    board.do(config(f0, f1), "C")
    for c in bm.attr_config_cmds(attr_config(win), win):   # attribution over the same windows as the monitor
        board.do(c, "A")
    board.do(bm.cmd_det_start(beats), "S")
    s0 = data["steps"][0]
    smp, rng = hw0.circ.compile_sampler(seed=40_000 + seed), np.random.default_rng(40_000 + seed)
    for _ in range(v5.K_REF):                       # reference windows right after calibration, as in v5.reference_windows
        measure(hw0, smp, rng, s0["pool0"], s0["pool1"])
    last_cal = 0.0
    for si, sd in enumerate(data["steps"][:n_steps]):
        t0 = time.perf_counter()
        hw = hws(cfg["phys"](si, n_all))
        recal = 0
        if period is not None and sd["t"] - last_cal >= period - 1e-9:   # labelled recalibration, then this step's window
            ciq, cst = sd["cal"]
            board.do(config(ciq[cst == 0].mean(), ciq[cst == 1].mean()), "C")
            last_cal, recal = sd["t"], 1
        base = 90_000 + 1000 * seed + si             # the same true outcomes as ler_comparison.run for this step
        det, obs, flip, st = measure(hw, hw.circ.compile_sampler(seed=base), np.random.default_rng(base), sd["pool0"], sd["pool1"])
        pred = np.asarray(matcher.decode_batch(det)).reshape(-1)
        k = int(np.sum(pred != obs))
        eiq, est = sd["ev"]
        dec = decisions(eiq)
        mis = 0.5 * (np.mean(dec[est == 1] == 0) + np.mean(dec[est == 0] == 1))
        upd = ""
        if adaptive:
            r = board.do(bm.cmd_update(*q(sd["unl"][p1_at(si, n_all)])), "U")
            upd = r[1] if len(r) == 2 else -1
        rec = board.record() or {}
        log.append(dict(arm=arm, step=si, t=sd["t"], errors=k, shots=win, ler=k / win, misassign=mis, flip=flip,
                        fire=float(det.mean()), window_count=rec.get("win_count", ""), armed=st >> 3 & 1, alarm=st >> 4 & 1,
                        updates=upd, recalibrated=recal, eta_used=rec.get("eta_used", ""), update_clocks=rec.get("update_clocks", ""),
                        overflow=rec.get("overflow", ""), attr_readout=rec.get("attr_readout", ""), attr_score=rec.get("attr_score", ""),
                        attr_windows=rec.get("attr_windows", ""), attr_ref=rec.get("attr_ref", ""),
                        board_timestamp=rec.get("timestamp", ""),
                        host_seconds=round(time.perf_counter() - t0, 4)))


def cmd_loop(a):
    import adaptive_boundary_v5 as v5
    import ler_comparison as lc
    out_files = ["board_steps.csv", "board_summary.md", "run_config.json"]
    os.makedirs(a.out_dir, exist_ok=True)
    clash = [f for f in out_files if os.path.exists(os.path.join(a.out_dir, f))]
    if clash and not a.force:
        sys.exit(f"refusing to overwrite {clash} in {a.out_dir}; use a new --out-dir or --force")
    sa = scenario_args(a)
    S = lc.scenarios(sa)
    if a.scenario not in S:
        sys.exit(f"unknown scenario; choose from {', '.join(S)}")
    cfg = S[a.scenario]
    seed = lc.TEST0 + a.seed_index
    print(f"building data for {a.scenario} (seed {seed})...", flush=True)
    data = lc.build_data(cfg, seed, a.seed_index, sa)
    p1_at = cfg["p1"] if callable(cfg["p1"]) else (lambda i, n: cfg["p1"])
    data["scale"] = data_scale(data, p1_at)
    n_steps = min(a.steps or len(data["steps"]), len(data["steps"]))
    cache = {}
    hws = lambda pp: cache.setdefault(round(pp, 5), lc.HW(pp))
    hw0 = hws(v5.P_PHYS)
    matcher = lc.design_matcher(data)
    etas = lc.read_etas(os.path.join(HERE, "adaptive_boundary_v5.csv"))
    link = open_link(a)
    mhz = clock_mhz(link)
    print(f"board on {link.port}, clock {mhz:.2f} MHz; {n_steps} steps x {len(a.arms)} arms", flush=True)
    board = Board(link)
    log = []
    for arm in a.arms:
        t0 = time.time()
        run_arm(board, arm, data, cfg, seed, hw0, hws, matcher, etas, n_steps, log, a.win)
        rows = [r for r in log if r["arm"] == arm]
        print(f"  {arm:13s} LER {100 * sum(r['errors'] for r in rows) / sum(r['shots'] for r in rows):.3f} %  "
              f"alarms {sum(r['alarm'] for r in rows)}  model mismatches so far {board.mismatches}  ({time.time() - t0:.0f} s)",
              flush=True)
    link.close()
    sw = None
    if a.win != v5.WIN and not a.no_software:
        print(f"--win {a.win} differs from the software window ({v5.WIN}): software comparison skipped")
        a.no_software = True
    if not a.no_software:
        print("software run of the same scenario and seed (ler_comparison.run)...", flush=True)
        r = lc.run(data, cfg["p1"], hw0, hws, matcher, etas, cfg["phys"], seed)
        sw = {arm: r[ARM_SOFTWARE[arm]]["k"][:n_steps] for arm in a.arms}
    with open(os.path.join(a.out_dir, "board_steps.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(log[0].keys()) + (["software_errors"] if sw else []))
        w.writeheader()
        for row in log:
            if sw:
                row = dict(row, software_errors=int(sw[row["arm"]][row["step"]]))
            w.writerow(row)
    clocks = [r["update_clocks"] for r in log if r["updates"] not in ("", -1) and r["update_clocks"] != ""]
    L = [f"# Board-in-the-loop run: {a.scenario}, seed {seed}", "",
         ("Model only (--sim), no hardware. " if a.sim else f"Arty A7-100T on {link.port}, board clock {mhz:.2f} MHz. ")
         + f"{n_steps} steps, {a.win} shots ({a.win * v5.D} QEC rounds) per monitor window, d = {v5.D}, physical error {v5.P_PHYS}. The board classifies every point, "
         "runs the drift monitor and re-centres its boundary; the host samples Stim outcomes, applies the board's decisions, "
         "decodes with a fixed PyMatching decoder and reloads labelled centroids for the periodic arms. Each window is measured at "
         "the boundary from before that step's update; the periodic arms reload first, as in ler_comparison.", "",
         f"Board replies checked against the bit-exact model: {board.commands} commands, {board.mismatches} mismatches.", "",
         "| arm | errors / shots | LER (%) [95% CI] | software counterpart | software LER (%) | mean misassignment (%) | alarms | updates |",
         "|---|---|---|---|---|---|---|---|"]
    for arm in a.arms:
        rows = [r for r in log if r["arm"] == arm]
        k, n = sum(r["errors"] for r in rows), sum(r["shots"] for r in rows)
        lo, hi = lc.wilson(k, n)
        sws = f"{100 * sum(sw[arm]) / n:.3f}" if sw else "not run"
        L.append(f"| {arm} | {k} / {n} | {100 * k / n:.3f} [{100 * lo:.3f}, {100 * hi:.3f}] | {ARM_SOFTWARE[arm]} | {sws} | "
                 f"{100 * np.mean([r['misassign'] for r in rows]):.3f} | {sum(r['alarm'] for r in rows)} | "
                 f"{sum(r['updates'] for r in rows if r['updates'] not in ('', -1))} |")
    if clocks and not a.sim:
        L += ["", f"Re-centring update on the board: {min(clocks)}-{max(clocks)} clocks per batch of "
              f"{len(data['steps'][0]['unl'][p1_at(0, len(data['steps']))])} points"
              + ("" if a.sim else f" ({min(clocks) / mhz:.2f}-{max(clocks) / mhz:.2f} us at {mhz:.1f} MHz)") + "."]
    L += ["", "Software and board arms use the same Stim outcomes per step; they differ through the Q1.15 discriminator, the "
          "fixed-point update and, for gated, the alarm window (see board_host.py)."]
    if board.first_mismatches:
        L += ["", "First mismatches:", ""] + [f"- {m}" for m in board.first_mismatches]
    open(os.path.join(a.out_dir, "board_summary.md"), "w").write("\n".join(L) + "\n")
    import pymatching
    import stim
    json.dump(dict(args=vars(a), port=link.port, clock_mhz=round(mhz, 3), data_scale=data["scale"], git_commit=git_commit(),
                   host=platform.platform(), python=sys.version.split()[0], numpy=np.__version__, stim=stim.__version__,
                   pymatching=pymatching.__version__, time=time.strftime("%Y-%m-%d %H:%M:%S"), cmd=" ".join(sys.argv),
                   commands=board.commands, model_mismatches=board.mismatches),
              open(os.path.join(a.out_dir, "run_config.json"), "w"), indent=1)
    print("\n".join(L))
    print(f"\nwrote {a.out_dir}/board_summary.md, board_steps.csv, run_config.json")
    return 0 if board.mismatches == 0 else 1


def cmd_attribution(a):
    """Readout-vs-physical attribution on the board, calibrated: at each readout-error level (multiples of e0 = 1%, e1 = 2%)
    the board records 6 healthy reference windows, then Stim windows of every drift kind (held-out levels of
    rtl/validate_attribution_model.py) are streamed in. The board's decision and score for each window are compared with the
    float classifier on the same windows and checked against the bit-exact model."""
    import attribution_model as am
    from sklearn.metrics import roc_auc_score
    sys.path.insert(0, os.path.join(HERE, "rtl"))
    from attribution_heldout import PHYSICAL, READOUT
    from validate_attribution_model import Src, read_sizes
    names = ["attribution_board.md", "attribution_board.csv", "attribution_board.json"]
    os.makedirs(a.out_dir, exist_ok=True)
    if any(os.path.exists(os.path.join(a.out_dir, n)) for n in names) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    cfg = json.load(open(ATTR_CFG))
    fc = cfg["float_classifier"]
    w, b, mu, sd = (np.asarray(fc[k], float) for k in ("w", "b", "mean", "scale"))
    sizes = read_sizes(os.path.join(HERE, "results", "attribution_heldout", "attribution_heldout.md"))
    pairs, _, _, _ = am.layout()
    link = open_link(a)
    mhz = clock_mhz(link)
    board = Board(link)
    coef = attr_config(a.win)
    # 'S' and 'C' first, so that the board's state no longer depends on earlier commands (e.g. a previous check run)
    board.do(bm.cmd_det_start(a.win * am.BEATS), "S")
    inv, prior = rm.constants(0.01, 0.3)
    board.do(bm.cmd_config(rm.centroid_to_fix(-0.3), rm.centroid_to_fix(0.3), inv, prior, 0, 0, False, 1), "C")
    for c in bm.attr_config_cmds(coef, a.win):
        board.do(c, "A")
    print(f"board on {link.port}, clock {mhz:.2f} MHz; readout-error levels {a.bases}; {len(READOUT + PHYSICAL)} kinds x {len(a.levels)} "
          f"levels x {a.n_win} windows of {a.win} shots each", flush=True)
    rows, t0 = [], time.time()
    send = lambda det: board.do(bm.cmd_det_data(am.beats_of(det)), "D")
    for bi, base in enumerate(a.bases):
        board.do(bm.cmd_det_start(a.win * am.BEATS), "S")       # new reference for this readout-error level
        h = Src("healthy", 0.0, 7_999_000 + bi, base)
        Fs = Ts = 0
        for _ in range(am.K_REF):
            det = h.window(a.win)
            send(det)
            F, T = am.features_int(det, pairs)
            Fs, Ts = Fs + F, Ts + T
        r = board.record() or {}
        if not r.get("attr_ref_done"):
            print("  warning: the board does not report its reference as complete", flush=True)
        for ki, kind in enumerate(READOUT + PHYSICAL):
            for li, lev in enumerate(a.levels):
                src = Src(kind, sizes[(kind, lev)], 7_000_000 + a.win + 100_000 * bi + 1000 * ki + 10 * li, base)
                for j in range(a.n_win):
                    det = src.window(a.win)
                    send(det)
                    r = board.record() or {}
                    F, T = am.features_int(det, pairs)
                    x = (np.array(am.float_features(am.K_REF * F - Fs, am.K_REF * T - Ts, a.win)) - mu) / sd
                    pf = 1 / (1 + np.exp(-(b + float(w @ x))))
                    rows.append(dict(base=base, kind=kind, level=lev, window=j, readout_drift=int(kind in READOUT),
                                     board_readout=r.get("attr_readout", ""), board_score=r.get("attr_score", ""), F=r.get("attr_F", ""),
                                     T=r.get("attr_T", ""), dF=r.get("attr_dF", ""), dT=r.get("attr_dT", ""),
                                     float_probability=round(pf, 6), float_readout=int(pf >= 0.5)))
                print(f"  {base}x {kind:10s} +{100 * lev:.0f}%  board says readout in {sum(x['board_readout'] for x in rows[-a.n_win:])}/{a.n_win}  "
                      f"mismatches so far {board.mismatches}  ({time.time() - t0:.0f} s)", flush=True)
    link.close()
    with open(os.path.join(a.out_dir, "attribution_board.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    res = []
    L = ["# Readout-vs-physical attribution on the board (calibrated against reference windows)", "",
         ("Model only (--sim), no hardware. " if a.sim else f"Arty A7-100T on {link.port}, board clock {mhz:.2f} MHz. ")
         + f"At each readout-error level (multiple of e0 = 1%, e1 = 2%) the board records 6 healthy reference windows; then Stim windows "
         f"of {a.win} shots of each drift kind, tuned to fire-rate rises of {', '.join(f'+{100 * l:.0f}%' for l in a.levels)} (drift sizes of "
         "attribution_heldout.py), are streamed in as syndrome beats. The board computes the rises in fire rate and round-to-round "
         "correlation over its reference and the integer classifier score (rtl/attribution.v); the float classifier "
         "(rtl/validate_attribution_model.py) sees the same windows and the same reference. Positive class = readout drift.", "",
         f"Board replies checked against the bit-exact model: {board.commands} commands, {board.mismatches} mismatches.", "",
         "| readout-error level | test set | readout / physical windows | AUC board | AUC float | accuracy board | accuracy float | same decision |",
         "|---|---|---|---|---|---|---|---|"]
    for base in a.bases:
        for label, phys in (("all kinds", PHYSICAL), ("without reset", tuple(k for k in PHYSICAL if k != "reset"))):
            x = [r for r in rows if r["base"] == base and r["kind"] in READOUT + phys]
            y = np.array([r["readout_drift"] for r in x])
            sb = np.array([float(r["board_score"]) for r in x])
            db = np.array([r["board_readout"] for r in x])
            pf = np.array([r["float_probability"] for r in x])
            df = np.array([r["float_readout"] for r in x])
            q = dict(base=base, set=label, auc_board=roc_auc_score(y, sb), auc_float=roc_auc_score(y, pf), acc_board=float(np.mean(db == y)),
                     acc_float=float(np.mean(df == y)), agreement=float(np.mean(db == df)), n_readout=int(y.sum()), n_physical=int((1 - y).sum()))
            res.append(q)
            L.append(f"| {base}x | {label} | {q['n_readout']} / {q['n_physical']} | {q['auc_board']:.4f} | {q['auc_float']:.4f} | "
                     f"{q['acc_board']:.4f} | {q['acc_float']:.4f} | {q['agreement']:.4f} |")
    L += ["", "| kind | class | " + " | ".join(f"decided readout at {x}x" for x in a.bases) + " |", "|---|---|" + "---|" * len(a.bases)]
    for kind in READOUT + PHYSICAL:
        cells = []
        for base in a.bases:
            x = [r for r in rows if r["kind"] == kind and r["base"] == base]
            cells.append(f"{sum(r['board_readout'] for r in x)} / {len(x)}")
        L.append(f"| {kind} | {'readout' if kind in READOUT else 'physical'} | " + " | ".join(cells) + " |")
    if board.first_mismatches:
        L += ["", "First mismatches:", ""] + [f"- {m}" for m in board.first_mismatches]
    open(os.path.join(a.out_dir, "attribution_board.md"), "w").write("\n".join(L) + "\n")
    json.dump(dict(args=vars(a), port=link.port, clock_mhz=round(mhz, 3), results=res, commands=board.commands,
                   model_mismatches=board.mismatches, time=time.strftime("%Y-%m-%d %H:%M:%S"), cmd=" ".join(sys.argv),
                   host=platform.platform(), python=sys.version.split()[0]), open(os.path.join(a.out_dir, "attribution_board.json"), "w"), indent=1)
    print("\n".join(L))
    print(f"\nwrote {a.out_dir}/attribution_board.md, attribution_board.csv, attribution_board.json")
    return 0 if board.mismatches == 0 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("find", "check", "loop", "attribution"):
        p = sub.add_parser(name)
        p.add_argument("--port", default=None)
        p.add_argument("--sim", action="store_true", help="no board: the bit-exact model answers")
        if name == "check":
            p.add_argument("--out-dir", default=None)
        if name == "attribution":
            p.add_argument("--out-dir", required=True)
            p.add_argument("--win", type=int, default=1500, help="shots per window")
            p.add_argument("--n-win", type=int, default=15, help="windows per drift kind, level and readout-error level")
            p.add_argument("--bases", nargs="+", type=float, default=[1.0, 2.0], help="readout-error levels (x e0 = 1%%, e1 = 2%%)")
            p.add_argument("--levels", nargs="+", type=float, default=[0.3, 0.6, 1.5, 2.5], help="fire-rate rises (held-out levels)")
            p.add_argument("--force", action="store_true")
        if name == "loop":
            p.add_argument("--scenario", required=True)
            p.add_argument("--arms", nargs="+", default=["frozen", "periodic_24h", "fast", "gated"], choices=list(ARM_SOFTWARE))
            p.add_argument("--seed-index", type=int, default=0)
            p.add_argument("--steps", type=int, default=0, help="first N steps only (0 = all)")
            p.add_argument("--data-dir", default=os.path.join(HERE, "data"))
            p.add_argument("--no-software", action="store_true")
            p.add_argument("--win", type=int, default=1500, help="shots per monitor window (default 1500 as in the software; "
                           "smaller windows give finer detection latency, software comparison is then skipped)")
            p.add_argument("--out-dir", required=True)
            p.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "find":
        if a.sim:
            print("nothing to find with --sim")
            return 0
        return 0 if find_board() else 1
    return {"check": cmd_check, "loop": cmd_loop, "attribution": cmd_attribution}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
