"""
headline_table.py  --  the paper's headline table, built only from result files in this repository (nothing is re-run).

Part A, resources and latency per block (Vivado 2025.2, 100 MHz):
  results/board_vivado/blocks/                out-of-context place and route on the Artix-7 xc7a100t
  results/board_vivado/utilization_hierarchical.txt   the same blocks inside the placed and routed board design
  results/rfsoc_blocks/                       out-of-context place and route on the RFSoC xczu28dr-ffvg1517-2-e
Part B, behaviour on the Arty A7-100T:
  results/board_loop/*/board_steps.csv, run_config.json   recovery, detection latency, update time, model checks
  results/convergence_time/convergence.csv, results/board_attribution/attribution_board.json,
  results/board_check/board_check.json, results/classifier_latency/classifier_latency.json

Usage (repo root): python headline_table.py --out-dir results/headline_table
Outputs: headline_table.md, headline_table.csv
"""
import argparse
import csv
import glob
import json
import os
import re
import sys

BLOCKS = [("discriminator", "u_disc", "Classifier", "per readout channel"),
          ("recentre", "u_rc", "Boundary re-centring", "per readout channel"),
          ("fire_rate_detector", "u_det", "Drift monitor", "per surface-code patch (24 detectors, d = 5)"),
          ("attribution", "u_attr", "Readout-vs-physical attribution", "per surface-code patch (24 detectors, d = 5)")]
ONSET = 14


def summary(path):
    lines = open(path).read().strip().splitlines()
    head = [h.strip() for h in lines[1].split("|")]
    return lines[0], {r[0]: dict(zip(head, r)) for r in ([c.strip() for c in l.split("|")] for l in lines[2:])}


def device_luts(path):
    """Total LUTs of the device, from the 'Available' column of a Vivado utilization report."""
    m = re.search(r"\|\s*(?:Slice|CLB) LUTs\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*(\d+)\s*\|", open(path).read())
    if not m:
        sys.exit(f"{path}: no LUT line")
    return int(m.group(1))


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "headline_table"))
    a = ap.parse_args()
    R = "results"
    a7_title, a7 = summary(os.path.join(R, "board_vivado", "blocks", "blocks_summary.txt"))
    rf_title, rf = summary(os.path.join(R, "rfsoc_blocks", "blocks_summary.txt"))
    a7_lut = device_luts(os.path.join(R, "board_vivado", "blocks", "recentre_utilization.txt"))
    rf_lut = device_luts(os.path.join(R, "rfsoc_blocks", "recentre_utilization.txt"))
    hier = {}
    for l in open(os.path.join(R, "board_vivado", "utilization_hierarchical.txt")):
        c = [x.strip() for x in l.split("|")]
        if len(c) > 10 and c[1] in [b[1] for b in BLOCKS]:
            hier[c[1]] = dict(LUT=int(c[3]), FF=int(c[7]), BRAM=int(c[8]) + 0.5 * int(c[9]), DSP=int(c[10]))
    summ = open(os.path.join(R, "board_vivado", "summary.txt")).read()
    wns = re.search(r"WNS\) ([0-9.\-]+) ns", summ).group(1)
    whs = re.search(r"WHS\) ([0-9.\-]+) ns", summ).group(1)
    tot = re.search(r"Slice LUTs (\d+) of (\d+), Slice Registers (\d+) of \d+, DSPs (\d+) of \d+, Block RAM tiles ([0-9.]+)", summ)

    # update time over every board run
    clk = []
    runs = sorted(glob.glob(os.path.join(R, "board_loop", "*", "board_steps.csv")))
    for p in runs:
        clk += [int(r["update_clocks"]) for r in rows(p) if r["updates"] not in ("", "-1") and r["update_clocks"] != ""]
    lat = json.load(open(os.path.join(R, "classifier_latency", "classifier_latency.json")))
    if not lat["all_pass"]:
        sys.exit("classifier latency check did not pass")
    lt = lat["tests"]["point on every clock"]

    pct = lambda v, d: f"{100 * v / d:.2f}%" if 100 * v / d >= 0.01 else f"{100 * v / d:.3f}%"
    head = ["Block", "Scope", "Artix-7 LUT (in design)", "Artix-7 LUT, OOC (% of device)", "FF", "DSP", "BRAM tiles",
            "Fmax OOC (MHz)", "RFSoC LUT, OOC (% of device)", "RFSoC Fmax (MHz)", "Latency"]
    A, out = [], []
    for name, inst, label, scope in BLOCKS:
        x, y, h = a7[name], rf[name], hier[inst]
        if name == "discriminator":
            latency = f"{x['decision latency (clocks)']} clocks = {10 * int(x['decision latency (clocks)'])} ns, unchanged during updates"
        elif name == "recentre":
            latency = f"update {min(clk)}-{max(clk)} clocks = {min(clk) / 100:.2f}-{max(clk) / 100:.2f} us per 1500 points; off the readout path"
        else:
            latency = "one decision per monitor window; off the readout path"
        r = [label, scope, f"{h['LUT']:,} ({pct(h['LUT'], a7_lut)})",
             f"{int(x['LUT']):,} ({pct(int(x['LUT']), a7_lut)})", x["FF"], x["DSP"], x["BRAM tiles"], x["Fmax reg-to-reg (MHz)"],
             f"{int(y['LUT']):,} ({pct(int(y['LUT']), rf_lut)})", y["Fmax reg-to-reg (MHz)"], latency]
        A.append(r)
        out.append(dict(zip(head, r)))
    # ---------------------------------------------------------------- part B
    def errs(run, arm):
        x = [r for r in rows(os.path.join(R, "board_loop", run, "board_steps.csv")) if r["arm"] == arm]
        return sum(int(r["errors"]) for r in x), sum(int(r["shots"]) for r in x)
    seeds = ("", "_seed1", "_seed2")
    qk = sum(errs("quiet_q1" + s, "frozen")[0] for s in seeds)
    qn = sum(errs("quiet_q1" + s, "frozen")[1] for s in seeds)
    rec = {}
    for sc in ("step_q1", "slow_q1"):
        fk = sum(errs(sc + s, "frozen")[0] for s in seeds)
        rec[sc] = dict(frozen=100 * fk / qn, ratio=fk / qk)
        for arm in ("gated", "fast", "periodic_24h"):
            k = sum(errs(sc + s, arm)[0] for s in seeds)
            rec[sc][arm] = 100 * (fk - k) / (fk - qk)
    det = []
    for p in sorted(glob.glob(os.path.join(R, "board_loop", "step_q1*", "board_steps.csv"))):
        name = os.path.basename(os.path.dirname(p))
        win = json.load(open(os.path.join(os.path.dirname(p), "run_config.json")))["args"].get("win") or 1500
        al = [int(r["step"]) for r in rows(p) if r["arm"] == "frozen" and r["alarm"] == "1"]
        det.append((name, int(win), al[0] if al else None, sum(1 for s in al if s < ONSET)))
    detected = [d for d in det if d[2] == ONSET and d[3] == 0]
    conv = rows(os.path.join(R, "convergence_time", "convergence.csv"))

    def to_thr(src, thr):
        best = []
        for key in sorted({(r["seed"], r["arm"]) for r in conv if r["source"] == src}):
            rr = sorted((int(r["k"]), float(r["recovery"])) for r in conv if r["source"] == src and (r["seed"], r["arm"]) == key)
            ks = [k for k, _ in rr if all(v >= thr for kk, v in rr if kk >= k)]
            best.append(ks[0])
        return min(best), max(best)
    att = json.load(open(os.path.join(R, "board_attribution", "attribution_board.json")))
    auc = {(x["base"], x["set"]): x["auc_board"] for x in att["results"]}
    cmds = sum(json.load(open(p))["commands"] for p in glob.glob(os.path.join(R, "board_loop", "*", "run_config.json")))
    mism = sum(json.load(open(p))["model_mismatches"] for p in glob.glob(os.path.join(R, "board_loop", "*", "run_config.json")))
    chk = json.load(open(os.path.join(R, "board_check", "board_check.json")))
    chk_c = sum(t["commands"] for t in chk["tests"])
    chk_w = sum(t["wrong_replies"] for t in chk["tests"])
    smallest = min(d[1] for d in detected)
    B = [("LER increase under a 1-sigma step (frozen vs healthy, 3 seeds pooled)",
          f"{rec['step_q1']['ratio']:.1f}x ({100 * qk / qn:.3f}% -> {rec['step_q1']['frozen']:.3f}%)"),
         ("Recovery of the drift-induced LER increase, step drift (gated / always fast / periodic 24 h)",
          f"{rec['step_q1']['gated']:.1f}% / {rec['step_q1']['fast']:.1f}% / {rec['step_q1']['periodic_24h']:.1f}%"),
         ("Recovery, slow drift (gated / always fast / periodic 24 h)",
          f"{rec['slow_q1']['gated']:.1f}% / {rec['slow_q1']['fast']:.1f}% / {rec['slow_q1']['periodic_24h']:.1f}%"),
         ("Detection of the step (frozen boundary)",
          f"first window after onset in {len(detected)} of {len(det)} runs, no alarm before onset; smallest window {smallest} shots "
          f"= {5 * smallest} QEC rounds"),
         ("Updates to 90% / 95% recovery of misassignment after the step (board, 3 seeds, fast and gated)",
          "{}-{} / {}-{}".format(*to_thr("board", 0.90), *to_thr("board", 0.95))),
         ("Readout-vs-physical attribution AUC on the board (1x / 2x readout error; without reset errors)",
          f"{auc[(1.0, 'all kinds')]:.3f} / {auc[(2.0, 'all kinds')]:.3f}; {auc[(1.0, 'without reset')]:.3f} / {auc[(2.0, 'without reset')]:.3f}"),
         ("Board replies against the bit-exact model",
          f"{cmds:,} closed-loop commands, {mism} mismatches; hardware check {chk_c} commands, {chk_w} wrong; "
          f"attribution test {att['commands']:,} commands, {att['model_mismatches']} mismatches"),
         ("Classifier latency during updates (RTL simulation)",
          f"{lt['late_or_early_clocks']} late clocks in {lt['points_in']:,} points, {lt['points_classified_during_update']:,} of them during updates")]

    L = ["# Headline table", "", "Written by `headline_table.py` from the result files named in its docstring. Nothing was re-run.", "",
         "## A. Resources and latency per block (Vivado 2025.2, 100 MHz clock)", "",
         f"Artix-7: {a7_title}. In design: the placed and routed board design, xc7a100t, WNS {wns} ns, WHS {whs} ns, "
         f"{int(tot.group(1)):,} LUT / {int(tot.group(3)):,} FF / {tot.group(4)} DSP / {tot.group(5)} BRAM tiles in total "
         f"(including the UART and command logic of the test set-up); device {a7_lut:,} LUT. RFSoC: " + rf_title + f", device {rf_lut:,} LUT. Fmax is estimated from the slack at "
         "the 100 MHz constraint (1000 / (10 - WNS)). FF, DSP and BRAM are the Artix-7 out-of-context values.", "",
         "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    L += ["| " + " | ".join(str(c) for c in r) + " |" for r in A]
    L += ["", "## B. Behaviour on the Arty A7-100T (d = 5, physical error 0.001, 1500 shots per window)", "",
          "| quantity | value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in B]
    L += ["", "## Notes", "",
          "- Healthy = the no-drift run (quiet_q1) of the same seeds. Recovery = (frozen - arm) / (frozen - healthy), errors pooled.",
          "- One update uses 1500 unlabelled points: about 1500 QEC rounds at one readout per round per channel, about 1.5 ms at an "
          "assumed 1 us round (not measured), plus the update itself.",
          "- The periodic arm's downtime is not in its LER; see results/periodic_downtime/.",
          "- Monitor and attribution serve one surface-code patch; classifier and re-centring are needed once per readout channel."]
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "headline_table.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(a.out_dir, "headline_table.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["part", "item", "value"])
        for r in out:
            for k in head[1:]:
                w.writerow(["A", f"{r['Block']}: {k}", r[k]])
        for k, v in B:
            w.writerow(["B", k, v])
    print("\n".join(L))


if __name__ == "__main__":
    main()
