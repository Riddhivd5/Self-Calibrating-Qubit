"""
threshold_check.py  --  where do the d = 5 and d = 7 logical error rate curves cross for the noise model of the sweep?

results/noise_sweep/noise_sweep_table.md calls p = 0.007 "about the threshold of this noise model (2% baseline readout error)".
This script produces the curves behind that statement: rotated surface code, circuit-level depolarising noise p, a readout flip
probability of 2% before every measurement, d rounds, PyMatching built from the circuit's own detector error model.
Above the crossing a larger code is worse than a smaller one. The crossing is found by linear interpolation of
LER(d = 5) - LER(d = 7) between the two neighbouring p values where it changes sign.

Usage (repo root; about 2 minutes): python threshold_check.py [--out-dir results/threshold_check]
Stim samples differ between computers, so verify.py does not rerun this; check_claims.py reads the saved result.
"""
import argparse
import json
import os

import numpy as np
import pymatching
import stim

from drift_framework import build_circuit

P = (0.006, 0.0065, 0.007, 0.0075, 0.008, 0.0085, 0.009)
READOUT = 0.02
SHOTS = 300000


def ler(d, p, seed):
    c = build_circuit(d, p_readout=READOUT, p_phys=p)
    m = pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True))
    det, obs = c.compile_detector_sampler(seed=seed).sample(SHOTS, separate_observables=True)
    pred = np.asarray(m.decode_batch(det)).reshape(-1)
    k = int(np.sum(pred != obs[:, 0]))
    return k, k / SHOTS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join("results", "threshold_check"))
    a = ap.parse_args()
    rows = []
    for i, p in enumerate(P):
        k5, l5 = ler(5, p, 100 + i)
        k7, l7 = ler(7, p, 200 + i)
        rows.append(dict(p=p, errors_d5=k5, ler_d5=l5, errors_d7=k7, ler_d7=l7, diff=l5 - l7))
        print(f"p={p}: d5 {100 * l5:.3f}%  d7 {100 * l7:.3f}%", flush=True)
    cross = None
    for r0, r1 in zip(rows, rows[1:]):
        if r0["diff"] > 0 >= r1["diff"]:
            cross = r0["p"] + (r1["p"] - r0["p"]) * r0["diff"] / (r0["diff"] - r1["diff"])
            break
    out = dict(readout_flip=READOUT, shots=SHOTS, rounds="d", stim=stim.__version__, pymatching=pymatching.__version__, rows=rows, crossing=cross)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "threshold_check.json"), "w", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    L = ["# Threshold of the noise model of the sweep (d = 5 vs d = 7)", "",
         f"Rotated surface code, circuit-level depolarising noise p, {100 * READOUT:.0f}% readout flip before every measurement, d rounds, "
         f"{SHOTS:,} shots per point, PyMatching from the circuit's own detector error model. LER in percent; one standard error is at most "
         f"{100 * np.sqrt(0.1 * 0.9 / SHOTS):.2f} points.", "", "| p | LER d = 5 | LER d = 7 | d = 5 minus d = 7 |", "|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['p']} | {100 * r['ler_d5']:.3f} | {100 * r['ler_d7']:.3f} | {100 * r['diff']:+.3f} |")
    L += ["", f"The curves cross at p = {cross:.4f} (linear interpolation of the difference)." if cross else "No sign change in the range."]
    with open(os.path.join(a.out_dir, "threshold_check.md"), "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
