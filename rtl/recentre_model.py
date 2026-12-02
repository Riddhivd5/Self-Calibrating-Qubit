"""
recentre_model.py -- bit-exact integer model of the label-free boundary update (the EM+pi step of adaptive_boundary_v5.em_step
followed by c <- (1 - eta) c + eta c_EM), the reference the re-centring RTL must match.

Float version (adaptive_boundary_v5):
    l1 - l0 = log(pi / (1 - pi)) + (|x - c0|^2 - |x - c1|^2) / (2 sig2)
    r       = sigmoid(l1 - l0)                         (clipped at |l1 - l0| = 50)
    c1_EM   = sum r x / sum r,   c0_EM = sum (1 - r) x / sum (1 - r)     (a centroid is kept if its weight is <= 10)
    c      <- (1 - eta) c + eta c_EM
Hardware form used here: |x - c0|^2 - |x - c1|^2 = 2 (w . x + h), w = c1 - c0, h = (|c0|^2 - |c1|^2) / 2, so the logit is
LINEAR in x:  z = alpha I + beta Q + gamma,  alpha = wI / sig2, beta = wQ / sig2, gamma = h / sig2 + L, L = log(pi/(1-pi)).
That is the same multiply-add as the discriminator. alpha, beta, gamma are recomputed once per update batch; sig2 and pi are
calibration constants (SPEC.md: sig2 fixed from the labelled calibration, pi estimated once and held), loaded as INV_SIG2 and L.

Number formats (all integers; ">>" is an arithmetic shift, i.e. floor, as Verilog >>> on signed values):
    I, Q          Q1.15 int16, as rtl/iq_fixedpoint.py (raw IBM units / 2^28)
    c0, c1        signed, FRAC_C = 23 fractional bits (state of the update)
    INV_SIG2      unsigned, FRAC_S = 16 (1 / sig2 in normalised units)
    L, alpha, beta, gamma   signed, FRAC_Z = 16
    z index       acc = alpha*I + beta*Q + (gamma << 15) has 31 fractional bits; idx = clamp((acc >> 25) + 512, 0, 1023), i.e. z in
                  steps of 1/64 over [-8, 8)
    r             SIGMOID_LUT[idx], unsigned, R_BITS = 12 (4096 = 1.0); entry = round(4096 * sigmoid(z at the bin centre))
    sums          R1 = sum r,  XI1 = sum r*I,  XQ1 = sum r*Q,  SI = sum I,  SQ = sum Q;  R0 = n*4096 - R1, XI0 = (SI << 12) - XI1
    c_EM          (X << 8) / R with division truncating toward zero (as Verilog "/" on signed values): FRAC 15 + 12 + 8 - 12 = 23
    eta           unsigned Q0.16 (0.3 -> 19661, 0.9 -> 58982)
    update        c <- c + ((eta * (c_EM - c)) >> 16)
Differences from the float version (measured in rtl/validate_recentre.py, not assumed): the logit is clamped at |z| = 8 instead of
50 (sigmoid(8) = 0.99966), r has 12 bits, z is binned to 1/64.
"""
import math

import numpy as np

FRAC_IQ, FRAC_C, FRAC_S, FRAC_Z, R_BITS, ETA_FRAC = 15, 23, 16, 16, 12, 16
LUT_BITS, Z_STEP_LOG2, Z_RANGE = 10, 6, 8          # 1024 entries, step 1/64, z in [-8, 8)
R_ONE = 1 << R_BITS
MIN_WEIGHT = 10 * R_ONE                             # a centroid moves only if its soft count exceeds 10 (strictly)


def _lut():
    n = 1 << LUT_BITS
    z = (np.arange(n) - n // 2 + 0.5) / (1 << Z_STEP_LOG2)
    return np.round(R_ONE / (1 + np.exp(-z))).astype(np.int64)


SIGMOID_LUT = _lut()


def tdiv(a, b):
    """Integer division truncating toward zero (Verilog semantics), b > 0."""
    q = abs(a) // b
    return q if a >= 0 else -q


def to_fix(x, frac):
    return int(round(x * (1 << frac)))


def eta_q16(eta):
    return to_fix(eta, ETA_FRAC)


def constants(sig2, pi):
    """Calibration constants from the normalised-unit cloud variance sig2 and the |1> share pi (clipped to [0.02, 0.98])."""
    pi = min(max(pi, 0.02), 0.98)
    return to_fix(1.0 / sig2, FRAC_S), to_fix(math.log(pi / (1 - pi)), FRAC_Z)


def logit_coefs(c0, c1, inv_sig2, L):
    """(alpha, beta, gamma) at FRAC_Z from centroids (each a pair of FRAC_C ints)."""
    wI, wQ = c1[0] - c0[0], c1[1] - c0[1]
    sq = c0[0] * c0[0] + c0[1] * c0[1] - c1[0] * c1[0] - c1[1] * c1[1]      # FRAC 46
    h = sq >> (FRAC_C + 1)                                                    # /2, FRAC 23
    sh = FRAC_C + FRAC_S - FRAC_Z                                             # 23
    return (wI * inv_sig2) >> sh, (wQ * inv_sig2) >> sh, ((h * inv_sig2) >> sh) + L


def responsibilities(i, q, alpha, beta, gamma):
    acc = np.asarray(i, np.int64) * alpha + np.asarray(q, np.int64) * beta + (gamma << FRAC_IQ)
    sh = FRAC_Z + FRAC_IQ - Z_STEP_LOG2                                       # 25
    idx = np.clip((acc >> sh) + (1 << (LUT_BITS - 1)), 0, (1 << LUT_BITS) - 1)
    return SIGMOID_LUT[idx]


def batch_sums(i, q, alpha, beta, gamma):
    i = np.asarray(i, np.int64); q = np.asarray(q, np.int64)
    r = responsibilities(i, q, alpha, beta, gamma)
    return dict(n=len(i), R1=int(r.sum()), XI1=int((r * i).sum()), XQ1=int((r * q).sum()), SI=int(i.sum()), SQ=int(q.sum()))


def em_update(c0, c1, s, eta):
    """New (c0, c1) from the batch sums s and eta (Q0.16)."""
    R1 = s["R1"]; R0 = s["n"] * R_ONE - R1
    XI0, XQ0 = (s["SI"] << R_BITS) - s["XI1"], (s["SQ"] << R_BITS) - s["XQ1"]
    sh = FRAC_C - FRAC_IQ                                                     # 8
    e0 = (tdiv(XI0 << sh, R0), tdiv(XQ0 << sh, R0)) if R0 > MIN_WEIGHT else c0
    e1 = (tdiv(s["XI1"] << sh, R1), tdiv(s["XQ1"] << sh, R1)) if R1 > MIN_WEIGHT else c1
    step = lambda c, e: c + ((eta * (e - c)) >> ETA_FRAC)
    return (step(c0[0], e0[0]), step(c0[1], e0[1])), (step(c1[0], e1[0]), step(c1[1], e1[1]))


def update(i, q, c0, c1, inv_sig2, L, eta):
    """One full update on a batch of Q1.15 points: logit coefficients, sums, EM step, eta step."""
    a, b, g = logit_coefs(c0, c1, inv_sig2, L)
    return em_update(c0, c1, batch_sums(i, q, a, b, g), eta)


def centroid_to_fix(c):
    """Complex centroid in normalised units -> FRAC_C pair."""
    return (to_fix(c.real, FRAC_C), to_fix(c.imag, FRAC_C))


def centroid_to_float(c):
    return complex(c[0], c[1]) / (1 << FRAC_C)


def discriminator_coefs(c0, c1):
    """Q1.15 (a, b, c) for rtl/discriminator.v from the centroids: state 1 iff w . x + h >= 0 (perpendicular bisector).
    Unlike discriminator_model.boundary_to_q15 the coefficients are not rescaled, so no division is needed on chip."""
    wI, wQ = c1[0] - c0[0], c1[1] - c0[1]
    h = (c0[0] * c0[0] + c0[1] * c0[1] - c1[0] * c1[0] - c1[1] * c1[1]) >> (FRAC_C + 1)
    sh = FRAC_C - FRAC_IQ
    sat = lambda v: max(-(1 << 15), min((1 << 15) - 1, v >> sh))
    return sat(wI), sat(wQ), sat(h)
