"""
verify.py  --  regenerate the figures, tables and reports from the saved raw results and compare them with the repository.

The tracked files of the repository are copied to a temporary folder and every step runs there, so nothing in the repository
changes. Text outputs (.md, .csv, .json, .txt) must come out byte for byte identical. Figures (.png, .pdf) are redrawn and
reported, but not compared byte for byte: fonts and the PDF creation date differ between computers. After the steps,
check_claims.py recomputes every number of the paper.

  python verify.py           report steps (seconds): figures, tables and summaries from the saved per-window files
  python verify.py --rtl     also the RTL simulations (Icarus Verilog), about 30-45 minutes; their reports must match
                             after run times are removed

Not re-run here (long simulations; their per-window outputs are the raw data the steps above read): results/closed_loop,
periodic_downtime, gating, noise_sweep, attribution_heldout, attribution_fixed_point, attribution_features, threshold_check,
sgd_boundary, decoder_check, detector_scoring, gate1_149, gate2, regression; and the board runs (closed loop, latency test) and
Vivado reports, which need the hardware.
Each of those folders names the script and command that made it.

Usage (repo root, needs git; --rtl also needs iverilog): python verify.py [--rtl]
Exit code 0 only when every step and every claim passes.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

PY = sys.executable
REPORTS = [  # (step, command, outputs)
    ("board-loop summary", ["board_results_report.py"], ["results/board_loop/README.md"]),
    ("closed-loop table and figure", ["closed_loop_report.py", "results/closed_loop"],
     ["results/closed_loop/closed_loop_table.md", "results/closed_loop/closed_loop_figure.png", "results/closed_loop/closed_loop_figure.pdf"]),
    ("convergence time", ["convergence_time.py", "--out-dir", "results/convergence_time"],
     ["results/convergence_time/convergence.md", "results/convergence_time/convergence.csv"]),
    ("noise-regime sweep summary", ["noise_sweep_report.py", "results/noise_sweep"], ["results/noise_sweep/"]),
    ("gating summary", ["summarise_gating.py", "results/gating"], ["results/gating/gating_summary.md"]),
    ("attribution ROC figure (simulation)", ["roc_figure.py", "results/attribution_heldout", "--window", "1500"],
     ["results/attribution_heldout/roc_figure_w1500.png", "results/attribution_heldout/roc_figure_w1500.pdf"]),
    ("real-snapshot checks", ["real_event_checks.py", "--out-dir", "results/real149", "--force"],
     ["results/real149/real_event_checks.txt", "results/real149/real_event_checks.csv"]),
    ("headline figure 1", ["headline_ler_figure.py"], ["results/ler_over_time/"]),
    ("headline figure 2", ["headline_detector_figure.py"], ["results/detector_figure/"]),
    ("headline table", ["headline_table.py"], ["results/headline_table/"]),
    ("generator validation (Lienhard et al., real snapshots, drift)", ["generator_validation.py"], ["results/generator_validation/"]),
    ("frozen test vectors (checksums, bit-exact models)", ["rtl/frozen_vectors.py", "--out-dir", "results/frozen_vectors"],
     ["results/frozen_vectors/frozen_vectors.md", "results/frozen_vectors/frozen_vectors.json"]),
    ("monitor reference check (bit-exact model; Stim samples differ between computers, so only run, not compared)",
     ["monitor_reference_check.py", "--out-dir", "results/monitor_reference_rerun"], []),
]
RTL = [  # (step, command, {output written by the step: file in the repository})
    ("classifier RTL", ["rtl/validate_discriminator.py", "--out-dir", "OUT", "--force"],
     {"rtl_validation.md": "results/rtl_validation/rtl_validation.md"}),
    ("re-centring model", ["rtl/validate_recentre.py", "--out-dir", "OUT"],
     {"recentre_model_check.md": "results/recentre_model_check/recentre_model_check.md"}),
    ("re-centring RTL", ["rtl/validate_recentre_rtl.py", "--out-dir", "OUT"],
     {"recentre_rtl_validation.md": "results/recentre_rtl_validation/recentre_rtl_validation.md"}),
    ("re-centring equivalence (reads the earlier block from git history, so it runs in the repository; it writes only to a "
     "temporary folder)", ["rtl/validate_recentre_equivalence.py", "--out-dir", "OUT"],
     {"recentre_equivalence.md": "results/recentre_equivalence/recentre_equivalence.md"}),
    ("drift monitor RTL", ["rtl/validate_detector.py", "--out-dir", "OUT"],
     {"detector_validation.md": "results/detector_rtl_v1_validation/detector_validation.md"}),
    ("attribution RTL", ["rtl/validate_attribution_rtl.py", "--config-dir", "results/attribution_fixed_point", "--out-dir", "OUT"],
     {"attribution_rtl_validation.md": "results/attribution_rtl_validation/attribution_rtl_validation.md"}),
    ("whole design through the serial pins", ["rtl/validate_board.py", "--out-dir", "OUT"],
     {"board_validation.md": "results/board_rtl_validation/board_validation.md"}),
    ("classifier latency during updates", ["rtl/validate_classifier_latency.py", "--out-dir", "OUT"],
     {"classifier_latency.md": "results/classifier_latency/classifier_latency.md"}),
    ("frozen test vectors through the RTL", ["rtl/frozen_vectors.py", "--rtl", "--out-dir", "OUT"],
     {"frozen_vectors_rtl.md": "results/frozen_vectors/frozen_vectors_rtl.md"}),
    ("on-chip classifier latency test (simulation, control and planted faults)", ["rtl/validate_latency_test.py", "--out-dir", "OUT"],
     {"latency_test_sim.md": "results/latency_test/latency_test_sim.md"}),
]
TEXT = (".md", ".csv", ".json", ".txt")
DURATION = re.compile(r"\(\s*[0-9.]+ ?s\)|[0-9.]+ s\b")


def files(root, p):
    full = os.path.join(root, p)
    if p.endswith("/"):
        return sorted(os.path.join(p, f) for f in os.listdir(full) if os.path.isfile(os.path.join(full, f)))
    return [p]


def run(cmd, cwd):
    t0 = time.time()
    r = subprocess.run([PY, "-B", *cmd], cwd=cwd, capture_output=True, text=True)
    return r.returncode, time.time() - t0, (r.stdout + r.stderr)[-1500:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rtl", action="store_true", help="also run the RTL simulations (about 30-45 minutes)")
    a = ap.parse_args()
    repo = os.path.dirname(os.path.abspath(__file__))
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, check=True).stdout.split("\0")
    tmp = tempfile.mkdtemp(prefix="verify_")
    for f in filter(None, tracked):
        os.makedirs(os.path.dirname(os.path.join(tmp, f)) or tmp, exist_ok=True)
        shutil.copy2(os.path.join(repo, f), os.path.join(tmp, f))
    bad = 0
    print(f"{len(tracked) - 1} tracked files copied to {tmp}\n")
    for name, cmd, outs in REPORTS:
        code, sec, log = run(cmd, tmp)
        msgs = []
        for o in outs:
            for f in files(repo, o):
                new = os.path.join(tmp, f)
                if not os.path.exists(new):
                    msgs.append(f"{f}: not written")
                elif f.endswith(TEXT):
                    if open(new, "rb").read() != open(os.path.join(repo, f), "rb").read():
                        msgs.append(f"{f}: DIFFERS")
                else:
                    msgs.append(f"{f}: redrawn")
        fail = code != 0 or any("DIFFERS" in m or "not written" in m for m in msgs)
        bad += fail
        print(f"{'FAIL' if fail else 'pass'}  {name}  ({sec:.0f} s)")
        for m in msgs:
            if fail or "redrawn" not in m:
                print(f"      {m}")
        if code != 0:
            print("      " + log.replace("\n", "\n      "))
    if a.rtl:
        print("\nRTL simulations (reports compared with run times removed)")
        for name, cmd, outs in RTL:
            out = tempfile.mkdtemp(prefix="rtl_", dir=tmp)
            code, sec, log = run([c.replace("OUT", out) for c in cmd], repo if "git history" in name else tmp)
            msgs = []
            for written, ref in outs.items():
                p = os.path.join(out, written)
                if not os.path.exists(p):
                    p = os.path.join(tmp, written)          # some scripts write to the working folder
                if not os.path.exists(p):
                    msgs.append(f"{written}: not written")
                elif DURATION.sub("", open(p).read()) != DURATION.sub("", open(os.path.join(repo, ref)).read()):
                    msgs.append(f"{ref}: DIFFERS")
            fail = code != 0 or bool(msgs)
            bad += fail
            print(f"{'FAIL' if fail else 'pass'}  {name}  ({sec / 60:.1f} min)")
            for m in msgs:
                print(f"      {m}")
            if code != 0:
                print("      " + log.replace("\n", "\n      "))
    code, _, log = run(["check_claims.py", "--out", os.path.join(tmp, "claims.md")], tmp)
    bad += code != 0
    print(f"\n{'pass' if code == 0 else 'FAIL'}  claims: {log.strip().splitlines()[-1]}")
    if code:
        print(log)
    shutil.rmtree(tmp, ignore_errors=True)
    print("\nALL PASS" if not bad else f"\n{bad} step(s) failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
