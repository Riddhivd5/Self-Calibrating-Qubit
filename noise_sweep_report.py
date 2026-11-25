"""noise_sweep_report.py -- one table of frozen / oracle / adaptive LER across code distance and physical error rate (hypothesis E2:
where does a frozen discriminator hurt, and how much of that does adaptation recover), from the ler_summary.md files that
ler_comparison.py wrote into results/noise_sweep/d<d>_p<p>/.

Usage (repo root): python noise_sweep_report.py results/noise_sweep
Writes <folder>/noise_sweep_table.md. All numbers are copied from the ler_summary.md files; nothing is recomputed except the
frozen / oracle ratio. Runs behind each folder:
    python ler_comparison.py --scenarios step_q1 slow_q1 --seeds 8 --no-detector --d <d> --pphys <p> --out-dir results/noise_sweep/d<d>_p<p>
"""
import glob
import os
import re
import sys

from closed_loop_report import parse

ARMS = [("em_pi_lag", "fixed step 0.3"), ("em_pi_fast_lag", "fast step 0.9"), ("gated_v5_lag", "gated (v5 alarm)")]
NAMES = {"step_q1": "Step, 1 sigma", "slow_q1": "Slow ramp to 1 sigma"}


def val(cell):
    return [float(x) for x in re.findall(r"[-+]?\d*\.\d+", cell)]


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "results/noise_sweep"
    pts = []
    for d in sorted(glob.glob(os.path.join(root, "d*_p*"))):
        m = re.search(r"d(\d+)_p([\d.]+)$", d)
        if m and os.path.exists(os.path.join(d, "ler_summary.md")):
            pts.append((int(m.group(1)), float(m.group(2)), parse(os.path.join(d, "ler_summary.md"))))
    pts.sort()
    L = ["# Noise-regime sweep: where a frozen discriminator hurts, and how much adaptation recovers (hypothesis E2)", "",
         "Controlled readout drift (generator q1, common-mode shift of 1 cloud sigma), rotated surface code, fixed PyMatching decoder built "
         "at the calibration-time readout error. 8 runs x 43 windows x 1500 shots per arm and point. LER in percent, pooled, with the 95% "
         "interval from resampling runs. Recovery = share of the frozen-to-oracle gap removed, 95% bootstrap interval over runs. All "
         "adaptive arms are scored ONLINE (each window at the boundary from before that window's data). The threshold of this noise model "
         "(2% baseline readout error) is about p = 0.007 (d = 5 and d = 7 curves cross between 0.006 and 0.008).", "",
         "The gated arm uses the alarm thresholds and step sizes tuned at d = 5, p = 0.001; they are not retuned at the other points. "
         "The fixed-step and fast-step arms have no tuned parameters.", ""]
    for scen in ("step_q1", "slow_q1"):
        L += [f"## {NAMES[scen]}", "",
              "| d | p | frozen | oracle | frozen / oracle | " + " | ".join(f"{n}: LER | {n}: recovery" for _, n in ARMS) + " |",
              "|---|---|---|---|---|" + "---|---|" * len(ARMS)]
        for d, p, S in pts:
            if scen not in S:
                continue
            A = S[scen]["arms"]
            fz, orc = val(A["frozen"]["resample"]), val(A["oracle"]["resample"])
            fz0, or0 = val(A["frozen"]["ler"])[0], val(A["oracle"]["ler"])[0]
            cells = [str(d), f"{p:g}", f"{100*fz0:.3f} [{100*fz[0]:.3f}, {100*fz[1]:.3f}]",
                     f"{100*or0:.3f} [{100*orc[0]:.3f}, {100*orc[1]:.3f}]", f"{fz0/or0:.1f}"]
            for arm, _ in ARMS:
                l0, lr = val(A[arm]["ler"])[0], val(A[arm]["resample"])
                cells += [f"{100*l0:.3f} [{100*lr[0]:.3f}, {100*lr[1]:.3f}]", A[arm]["rec"]]
            L.append("| " + " | ".join(cells) + " |")
        L.append("")
    out = os.path.join(root, "noise_sweep_table.md")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
