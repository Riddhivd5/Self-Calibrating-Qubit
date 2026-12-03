"""
validate_detector.py -- validate rtl/fire_rate_detector.v in RTL simulation (Icarus Verilog) against the bit-exact model
rtl/detector_model.py, and the integer model against the float alarm of adaptive_boundary_v5.ControllerV5.

RTL tests (every completed window of the RTL is compared with the model: count, armed, alarm, and the threshold):
  1. stim         real d = 5 syndrome windows from Stim (1500 shots, 120 detectors, 24 bits per beat): healthy reference, then
                  readout error raised step by step
  2. random       many calibrations on short windows; random event density, random gaps in det_valid, and windows built to have
                  exactly T - 1, T and T + 1 events
  3. edges        reference with zero variance (the 1e-4 floor decides), all-zero reference, all-ones windows, a reference so
                  high that no count can alarm (T = nmax + 1)
  4. reset        synchronous reset in the middle of a window
Float check: integer alarm vs ControllerV5 on random reference sets and on the Stim windows; every disagreement is tested for
being an exact tie (count exactly on the 1.3x or z = 3 boundary).

Usage (repo root; needs iverilog and vvp on PATH):  python rtl/validate_detector.py --out-dir results/<new folder>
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
import detector_model as dm

LANES, CNT_W = 24, 24
SEARCH_CLKS = 2000                # the threshold search must finish within this many clocks


class Stim:
    """Builds the per-clock stimulus and, alongside, the window-level outputs the RTL must produce."""

    def __init__(self):
        self.lines, self.expect = [], []
        self.search_gap = True          # leave SEARCH_CLKS idle clocks after the reference
        self.wb = 0
        self.cal = 0
        self._reset_state()

    def _reset_state(self):
        self.acc = self.beat = 0
        self.det = None                 # detector_model.Detector, None until start
        self.nmax = 0

    def idle(self, n=1, rst_n=1):
        for _ in range(n):
            self.lines.append(f"{rst_n} 0 0 0 {self.wb:x}")
        if not rst_n:
            self._reset_state()

    def start(self, win_beats):
        self.idle(2)                    # old window length until start: the last beat of the previous window is still in flight
        self.wb = win_beats
        self.lines.append(f"1 1 0 0 {self.wb:x}")
        self.acc = self.beat = 0
        self.nmax = win_beats * LANES
        self.det = dm.Detector(self.nmax)
        self.cal += 1

    def beat_(self, word, gap_p=0.0, rng=None):
        while rng is not None and rng.random() < gap_p:
            self.lines.append(f"1 0 0 {rng.integers(0, 1 << LANES):x} {self.wb:x}")      # invalid beats carry junk
        self.lines.append(f"1 0 1 {word:x} {self.wb:x}")
        self.acc += bin(word).count("1")
        self.beat += 1
        if self.beat == self.wb:
            n, self.acc, self.beat = self.acc, 0, 0
            if self.det is None:
                self.expect.append((n, 0, 0, None, 0))
            else:
                had_t = self.det.t is not None
                a = self.det.window(n)
                self.expect.append((n, int(a is not None), int(bool(a)), self.det.t, self.cal))
                if not had_t and self.det.t is not None and self.search_gap:
                    self.idle(SEARCH_CLKS)

    def window_bits(self, bits, gap_p=0.0, rng=None):
        """bits: flat 0/1 array of length win_beats * LANES."""
        w = bits.reshape(-1, LANES)
        weights = 1 << np.arange(LANES, dtype=np.int64)
        for row in w:
            self.beat_(int(row.astype(np.int64) @ weights), gap_p, rng)


def window_with_count(n, nmax, rng):
    b = np.zeros(nmax, np.uint8)
    b[rng.choice(nmax, n, replace=False)] = 1
    return b


def run_rtl(st, tmp):
    stim, resp, sim = (os.path.join(tmp, x) for x in ("stimulus.txt", "response.txt", "sim.vvp"))
    with open(stim, "w") as fh:
        fh.write("\n".join(st.lines) + "\n")
    subprocess.run(["iverilog", "-g2005", "-o", sim, os.path.join(HERE, "fire_rate_detector.v"),
                    os.path.join(HERE, "fire_rate_detector_tb.v")], check=True)
    subprocess.run(["vvp", "-n", sim], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
    rows = [l.split() for l in open(resp)]
    return rows


def compare(name, st, tmp):
    t0 = time.time()
    rows = run_rtl(st, tmp)
    xs = sum(1 for r in rows if r[0] == "X")
    got = [tuple(int(v) for v in r[1:]) for r in rows if r[0] != "X"]
    mism = {"count": 0, "armed": 0, "alarm": 0, "threshold": 0}
    for (n, arm, al, t, _), g in zip(st.expect, got):
        mism["count"] += g[0] != n
        mism["armed"] += g[1] != arm
        mism["alarm"] += g[2] != al
        if arm:
            mism["threshold"] += g[3] != t
    res = dict(test=name, cycles=len(st.lines), windows_expected=len(st.expect), windows_rtl=len(got),
               armed_windows=sum(e[1] for e in st.expect), alarms=sum(e[2] for e in st.expect),
               calibrations=len({e[4] for e in st.expect if e[1]}), x_outputs=xs, **{f"{k}_mismatches": v for k, v in mism.items()},
               seconds=round(time.time() - t0, 1))
    res["pass"] = (res["windows_expected"] == res["windows_rtl"] and xs == 0 and not any(mism.values()))
    print(f"{name:7s} cycles {res['cycles']:>8,}  windows {res['windows_rtl']:>5}/{res['windows_expected']:<5} armed {res['armed_windows']:>5} "
          f"alarms {res['alarms']:>4}  calibrations {res['calibrations']:>3}  mismatches {sum(mism.values())}  X {xs}  "
          f"{'PASS' if res['pass'] else 'FAIL'}", flush=True)
    return res


def stim_windows(seed=0):
    """Stim d = 5 windows: 6 reference + 10 healthy at readout error 0.01, then 5 windows at each raised level."""
    from drift_framework import build_circuit, sample_window
    levels = [0.01] * 16 + [p for p in (0.011, 0.012, 0.013, 0.015, 0.02, 0.03) for _ in range(5)]
    wins = []
    for k, p in enumerate(levels):
        det, _ = sample_window(build_circuit(5, p_readout=p, p_phys=0.001), 1500, seed=seed * 1000 + k)
        wins.append(det.astype(np.uint8).reshape(-1))
    return levels, wins


def float_check(stim_counts, rng, n_sets=20000):
    import adaptive_boundary_v5 as v5
    D = 1500 * 120
    out = {}
    tot = mism = ties = 0
    for _ in range(n_sets):
        mu = rng.uniform(1000, 20000)
        sd = rng.choice([0.0, 0.3, 2.0, 50.0, 200.0, 0.05 * mu])
        ref = np.clip(np.round(rng.normal(mu, sd, 6)), 0, D).astype(int)
        s1, s2 = dm.ref_sums(ref)
        t = dm.threshold_search(s1, s2, D)[0]
        c = v5.ControllerV5(ref / D)
        for n in list(rng.integers(0, D // 4, 20)) + [t - 1, t, t + 1]:
            if not 0 <= n <= D:
                continue
            tot += 1
            if c.alarm(n / D, 0) != dm.alarm(n, t):
                mism += 1
                e, v = 6 * n - s1, 6 * s2 - s1 * s1
                ties += (10 * 6 * n == 13 * s1) or (e > 0 and 10 ** 8 * e * e == 9 * max(10 ** 8 * v, s1 * s1))
    out["random"] = dict(windows=tot, disagreements=mism, disagreements_that_are_exact_ties=ties)
    ref = stim_counts[:6]
    t = dm.threshold_search(*dm.ref_sums(ref), D)[0]
    c = v5.ControllerV5(np.array(ref) / D)
    d = sum(c.alarm(n / D, 0) != dm.alarm(n, t) for n in stim_counts[6:])
    out["stim"] = dict(windows=len(stim_counts) - 6, disagreements=int(d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    out_md, out_js = os.path.join(a.out_dir, "detector_validation.md"), os.path.join(a.out_dir, "detector_validation.json")
    if (os.path.exists(out_md) or os.path.exists(out_js)) and not a.force:
        sys.exit(f"outputs exist in {a.out_dir}; use a new --out-dir or --force")
    rng = np.random.default_rng(2026)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        # 1. Stim windows
        levels, wins = stim_windows()
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        st.start(len(wins[0]) // LANES)
        for w in wins:
            st.window_bits(w)
        st.idle(4)
        r = compare("stim", st, tmp)
        stim_counts = [e[0] for e in st.expect]
        r["levels"] = levels; r["counts"] = stim_counts; r["alarm_per_window"] = [e[2] for e in st.expect]
        results.append(r)

        # 2. random calibrations on short windows
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        for cal in range(60):
            wb = int(rng.integers(130, 400)); nmax = wb * LANES
            st.start(wb)
            dens = rng.uniform(0.005, 0.3)
            ref_sd = rng.choice([0.0, 0.002, 0.02])
            for _ in range(6):
                p = float(np.clip(dens + rng.normal(0, ref_sd), 0, 1))
                st.window_bits((rng.random(nmax) < p).astype(np.uint8), gap_p=0.3, rng=rng)
            t = st.det.t
            for n in (t - 1, t, t + 1):
                if 0 <= n <= nmax:
                    st.window_bits(window_with_count(n, nmax, rng), gap_p=0.3, rng=rng)
            for _ in range(4):
                st.window_bits((rng.random(nmax) < rng.uniform(0, min(1, 3 * dens))).astype(np.uint8), gap_p=0.3, rng=rng)
        st.idle(4)
        results.append(compare("random", st, tmp))

        # 3. edges
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        wb = 150; nmax = wb * LANES
        st.start(wb)                                                  # zero-variance reference: floor decides
        for _ in range(6):
            st.window_bits(window_with_count(500, nmax, rng))
        t = st.det.t
        for n in (t - 1, t, t + 1, 500, 650, 651):
            st.window_bits(window_with_count(n, nmax, rng))
        st.start(wb)                                                  # all-zero reference
        for _ in range(6):
            st.window_bits(np.zeros(nmax, np.uint8))
        for n in (0, 1, 2, nmax):
            st.window_bits(window_with_count(n, nmax, rng))
        st.start(wb)                                                  # reference near full: no count can alarm
        for _ in range(6):
            st.window_bits(window_with_count(nmax - int(rng.integers(0, 3)), nmax, rng))
        for _ in range(2):
            st.window_bits(np.ones(nmax, np.uint8))
        st.idle(4)
        results.append(compare("edges", st, tmp))

        # 4. reset mid-window, then a fresh calibration
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        wb = 200; nmax = wb * LANES
        st.start(wb)
        for _ in range(8):
            st.window_bits((rng.random(nmax) < 0.05).astype(np.uint8))
        half = (rng.random(nmax // 2) < 0.05).astype(np.uint8).reshape(-1, LANES)
        for row in half:
            st.lines.append(f"1 0 1 {int(row.astype(np.int64) @ (1 << np.arange(LANES))):x} {st.wb:x}")
        st.idle(2, rst_n=0); st.idle(3)
        st.start(wb)
        for _ in range(9):
            st.window_bits((rng.random(nmax) < 0.05).astype(np.uint8))
        st.idle(4)
        results.append(compare("reset", st, tmp))

        # 5. long windows: large counts exercise the full arithmetic widths
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        for wb, dens, jitter in ((200000, 0.5, 0.0005), (524287, 0.9, 0.02), (524287, 0.05, 0.0), (100000, 0.001, 0.0002)):
            nmax = wb * LANES
            st.start(wb)
            def const_window(n):                    # n events, packed as full beats plus one partial beat
                full, rest = divmod(int(n), LANES)
                words = [(1 << LANES) - 1] * full + ([(1 << rest) - 1] if full < wb else [])
                words += [0] * (wb - len(words))
                for w in words:
                    st.beat_(w)
            for _ in range(6):
                const_window(np.clip(round(nmax * (dens + rng.normal(0, jitter))), 0, nmax))
            t = st.det.t
            for n in (t - 1, t):
                if 0 <= n <= nmax:
                    const_window(n)
        st.idle(4)
        results.append(compare("long", st, tmp))

        # 6. windows arriving while the search is still running: reported unarmed, with correct counts, then armed again
        st = Stim(); st.idle(3, rst_n=0); st.idle(3)
        st.search_gap = False
        wb = 130; nmax = wb * LANES
        st.start(wb)
        for _ in range(40):
            st.window_bits((rng.random(nmax) < 0.05).astype(np.uint8))
        st.idle(4)
        rows = run_rtl(st, tmp)
        got = [tuple(int(v) for v in r[1:]) for r in rows if r[0] != "X"]
        first = next(i for i, g in enumerate(got) if g[1])
        bad = len(got) != len(st.expect) or any(r[0] == "X" for r in rows)
        bad += sum(g[0] != e[0] for g, e in zip(got, st.expect))
        bad += sum(not (g[1] == 1 and g[2] == e[2] and g[3] == e[3]) for g, e in zip(got[first:], st.expect[first:]))
        bad += sum(g[1] != 0 or g[2] != 0 for g in got[:first])
        busy = dict(test="busy", cycles=len(st.lines), windows_expected=len(st.expect), windows_rtl=len(got),
                    armed_windows=len(got) - first, alarms=sum(g[2] for g in got), calibrations=1, x_outputs=0,
                    count_mismatches=int(bad), armed_mismatches=0, alarm_mismatches=0, threshold_mismatches=0,
                    unarmed_while_searching=first - 6, seconds=0.0)
        busy["pass"] = not bad and 0 < first - 6 <= SEARCH_CLKS // wb
        results.append(busy)
        print(f"busy    windows unarmed during search {first - 6}, mismatches {int(bad)}  {'PASS' if busy['pass'] else 'FAIL'}")

    fc = float_check(stim_counts, np.random.default_rng(1))
    ok = all(r["pass"] for r in results)
    iv = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    json.dump(dict(iverilog=iv, lanes=LANES, cnt_w=CNT_W, rtl=results, float_check=fc, all_pass=ok), open(out_js, "w"), indent=1)

    s = results[0]
    L = ["# RTL validation of the syndrome drift monitor (rtl/fire_rate_detector.v)", "",
         f"RTL simulation with {iv}; every window the RTL completes is compared with the bit-exact model rtl/detector_model.py "
         "(window count, armed flag, alarm, threshold). Simulation only: no board run, no resource or timing numbers.", "",
         f"Total: {sum(r['cycles'] for r in results):,} clock cycles, {sum(r['windows_rtl'] for r in results):,} windows, "
         f"{sum(r['calibrations'] for r in results)} calibrations, "
         f"{sum(sum(r[k] for k in r if k.endswith('_mismatches')) for r in results)} mismatches. "
         f"{'All tests pass.' if ok else 'FAILURES: see table.'}", "",
         "| test | clock cycles | windows (RTL / model) | armed | alarms | calibrations | count / armed / alarm / threshold mismatches | X outputs |",
         "|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['test']} | {r['cycles']:,} | {r['windows_rtl']} / {r['windows_expected']} | {r['armed_windows']} | {r['alarms']} | "
                 f"{r['calibrations']} | {r['count_mismatches']} / {r['armed_mismatches']} / {r['alarm_mismatches']} / {r['threshold_mismatches']} | {r['x_outputs']} |")
    L += ["", "## Stim windows (d = 5, physical error 0.001, 1500 shots, 120 detectors, 24 bits per beat)", "",
          "| readout error | windows | event counts | alarms |", "|---|---|---|---|"]
    lv = np.array(s["levels"]); cn = np.array(s["counts"]); al = np.array(s["alarm_per_window"])
    for i, p in enumerate(dict.fromkeys(s["levels"])):
        idx = np.where(lv == p)[0]
        label = f"{p} (first 6 = reference)" if i == 0 else f"{p}"
        L.append(f"| {label} | {len(idx)} | {cn[idx].min()}-{cn[idx].max()} | {al[idx].sum()} |")
    L += ["", "## Integer model vs float alarm (adaptive_boundary_v5.ControllerV5)", "",
          f"- Random reference sets: {fc['random']['windows']:,} windows, {fc['random']['disagreements']} disagreements, of which "
          f"{fc['random']['disagreements_that_are_exact_ties']} are exact ties (the count lies exactly on the 1.3x or z = 3 boundary; "
          "the float version rounds 0.3 to 0.30000000000000004 and alarms there, the integer version applies the strict '>' exactly).",
          f"- Stim windows: {fc['stim']['windows']} windows, {fc['stim']['disagreements']} disagreements.", "",
          "## Notes", "",
          "- No DSP multiplier: one bit-serial multiplier is shared by all calibration products. The threshold search takes under "
          f"{SEARCH_CLKS} clocks; windows that end during it are reported unarmed (test 'busy').",
          "- start must be asserted with det_valid low on that cycle and the two before it, so no beat is in flight.",
          "- Attribution features (round-to-round correlation, per-ancilla asymmetry) are not in this RTL yet."]
    open(out_md, "w").write("\n".join(L) + "\n")
    print(f"\nwrote {out_md} and {out_js}; all pass: {ok}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
