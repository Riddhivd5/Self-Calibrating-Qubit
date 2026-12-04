"""
attribution_model.py -- bit-exact integer model of rtl/attribution.v: readout-vs-physical attribution of a drift from the
syndrome stream alone, with the three features of drift_framework.features and a linear (logistic-regression) score.

Per window of N shots of the d = 5 rotated memory circuit (120 detectors = 5 beats of 24 per shot, the same beats the drift
monitor receives):
    c_i  = shots in which detector i fired                     (i = 0..119)
    B    = sum over shots and the 96 consecutive-round pairs (a, b) of the same ancilla of d_a AND d_b
    F    = sum_i c_i                                           fire rate      = F / (120 N)
    T    = N * B - sum_pairs c_a * c_b                         correlation    = T / (96 N^2)
    A_k  = sum of c_i over the detectors of ancilla k          (24 ancillas)
    h_k  = A_k * M_k, with M_k = round(2^s / (n_k * ref_k))    (M_k configured: n_k detectors, healthy rate ref_k of ancilla k)
    V    = 24 * sum h_k^2 - (sum h_k)^2,  R = floor(sqrt(V))   asymmetry      ~ R / (24 N 2^s)
    score = bias + af * F + at * T + ar * R                    decision: readout drift if score >= 0
The detector tables of the RTL (rtl/attr_layout.vh) are written by write_layout_vh().
These are exactly the software features (fire rate, mean excess co-firing, std across ancillas of the per-ancilla rate over
its healthy rate), up to the rounding of M_k and of the square root. The coefficients come from the logistic regression of
attribution_heldout.py folded into integers by `quantize_classifier`.
"""
import math

import numpy as np

DETS, LANES, BEATS = 120, 24, 5
N_ANC, N_PAIRS = 24, 96
M_BITS, COEF_BITS = 12, 32          # M_k unsigned 12 bits; af, at, ar signed 32 bits; bias signed 64 bits
SCORE_BITS = 80


def layout():
    """(pairs (96, 2), anc (120,), order of detectors grouped by ancilla, ancilla id of each group) for the board circuit."""
    from drift_framework import Layout, build_circuit
    lay = Layout(build_circuit(5, p_readout=0.0, p_phys=0.001))
    assert lay.anc.shape == (DETS,) and lay.pairs.shape == (N_PAIRS, 2) and lay.n_anc == N_ANC
    order = np.argsort(lay.anc, kind="stable")
    return lay.pairs.copy(), lay.anc.copy(), order, lay


def window_counts(det, pairs):
    """det: (N, 120) 0/1 -> per-detector counts c (120,), pair co-fire total B."""
    det = np.asarray(det, np.int64)
    return det.sum(0), int((det[:, pairs[:, 0]] & det[:, pairs[:, 1]]).sum())


def features_int(det, M, pairs=None, anc=None):
    """Integer features (F, T, R) of one window exactly as the RTL computes them."""
    if pairs is None:
        pairs, anc, _, _ = layout()
    n = int(np.asarray(det).shape[0])
    c, B = window_counts(det, pairs)
    c = [int(x) for x in c]
    F = sum(c)
    S = sum(c[a] * c[b] for a, b in pairs)
    T = n * B - S
    A = [0] * N_ANC
    for i in range(DETS):
        A[int(anc[i])] += c[i]
    h = [A[k] * int(M[k]) for k in range(N_ANC)]
    V = N_ANC * sum(x * x for x in h) - sum(h) ** 2
    R = math.isqrt(V)
    return F, T, R


def score_int(F, T, R, coef):
    bias, af, at, ar = coef
    return bias + af * F + at * T + ar * R


def check_ranges(n, M, coef):
    assert 0 < n < (1 << 16), "N must be below 65536 shots"
    assert all(0 <= int(m) < (1 << M_BITS) for m in M), "M_k must be 12-bit unsigned"
    bias, af, at, ar = coef
    assert -(1 << 63) <= bias < (1 << 63), "bias must be 64-bit signed"
    assert all(-(1 << (COEF_BITS - 1)) <= x < (1 << (COEF_BITS - 1)) for x in (af, at, ar)), "af/at/ar must be 32-bit signed"


def ancilla_weights(ref_rate, n_det, s):
    """M_k = round(2^s / (n_k * ref_k)) -- note ref_k is a per-DETECTOR rate averaged over the ancilla's detectors, and A_k
    sums n_k detectors, so h_k = A_k M_k ~ (per_anc_k / ref_k) * N * 2^s."""
    return [int(round((1 << s) / (n * r))) for n, r in zip(n_det, ref_rate)]


def choose_s(ref_rate, n_det):
    """Largest s with every M_k inside 12 bits."""
    s = 0
    while all(round((1 << (s + 1)) / (n * r)) < (1 << M_BITS) for n, r in zip(n_det, ref_rate)):
        s += 1
    return s


def quantize_classifier(w, b, mu, sigma, n, s):
    """Float logistic regression on standardised (fire, tcorr, asym) -> integer (bias, af, at, ar) with a common scale.
    score_float = b + sum w_j (x_j - mu_j) / sigma_j, x = (F/(120N), T/(96N^2), R/(24 N 2^s))."""
    w, mu, sigma = (np.asarray(v, float) for v in (w, mu, sigma))
    lin = w / sigma * np.array([1 / (DETS * n), 1 / (N_PAIRS * n * n), 1 / (N_ANC * n * 2.0 ** s)])
    c0 = b - float(np.sum(w * mu / sigma))
    G = int(math.floor(math.log2(((1 << (COEF_BITS - 1)) - 1) / np.max(np.abs(lin)))))
    a = [int(round(x * 2.0 ** G)) for x in lin]
    bias = int(round(c0 * 2.0 ** G))
    return (bias, *a), G


def write_layout_vh(path):
    """Write attr_layout.vh (pair and ancilla tables of rtl/attribution.v) from the circuit layout."""
    pairs, anc, order, _ = layout()
    last = [int(j == len(order) - 1 or anc[order[j]] != anc[order[j + 1]]) for j in range(len(order))]
    L = ["// attr_layout.vh -- generated by write_layout_vh() (rtl/attribution_model.py layout of the d = 5 rotated memory circuit).",
         "// Detector i = 24 * beat + lane. Do not edit by hand.",
         "function [13:0] pair_ab;  // {a, b} of consecutive-round pair k (same ancilla)", "    input [6:0] k;", "    case (k)"]
    L += [f"        7'd{k}: pair_ab = {{7'd{a}, 7'd{b}}};" for k, (a, b) in enumerate(pairs)]
    L += ["        default: pair_ab = 14'd0;", "    endcase", "endfunction", "",
          "function [12:0] ord_entry;  // {last of its ancilla, ancilla id, detector} of entry j, detectors grouped by ancilla",
          "    input [6:0] j;", "    case (j)"]
    L += [f"        7'd{j}: ord_entry = {{1'b{last[j]}, 5'd{anc[i]}, 7'd{i}}};" for j, i in enumerate(order)]
    L += ["        default: ord_entry = 13'd0;", "    endcase", "endfunction"]
    open(path, "w").write("\n".join(L) + "\n")


def beats_of(det):
    """(N, 120) 0/1 -> list of 24-bit beat words in arrival order (5 per shot, detector 24*p + j in bit j of beat p)."""
    w = np.asarray(det, np.int64).reshape(-1, LANES)
    return [int(v) for v in w @ (1 << np.arange(LANES, dtype=np.int64))]
