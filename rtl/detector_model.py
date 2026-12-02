"""
detector_model.py -- bit-exact integer model of the syndrome drift monitor (the v5 fire-rate alarm), the reference that
rtl/fire_rate_detector.v must match.

The float alarm in adaptive_boundary_v5.ControllerV5 is
    m = mean(ref_fire), s = max(std(ref_fire), 1e-4 * m)          (std with ddof = 0, K_REF = 6 reference windows)
    alarm  <=>  (fire - m) / s > 3.0   and   fire / m - 1 > 0.30
where fire = N / D, N = number of detection events in the window and D = shots x detectors (a constant). Written in the
integer counts N_k of the K reference windows, with S1 = sum N_k, S2 = sum N_k^2 and V = K*S2 - S1^2 (= K^2 * variance):
    z-test      K*N - S1 > 0   and   1e8 * (K*N - S1)^2 > 9 * max(1e8 * V, S1^2)        (the max is the 1e-4 floor on s)
    rise test   10 * K * N > 13 * S1
Both are exact integer comparisons (no division, no square root), so this model has no rounding at all. Both tests are
monotone in N, so they reduce to one integer threshold computed once at calibration:
    alarm  <=>  N >= T,   T = smallest N that passes both tests
The RTL computes T on chip with the binary search in `threshold_search` (same iteration order, so its intermediate states can be
compared too) and then needs only a counter and one comparison per window.

The float and integer versions can differ only when a float comparison sits exactly on its boundary (rounding of 3.0, 0.30 and
1e-4 in binary); `check_against_float` in rtl/validate_detector.py measures how often that happens.
"""
K_REF = 6
ZTHR_NUM, ZTHR_DEN = 3, 1            # z > 3
RISE_NUM, RISE_DEN = 13, 10          # fire / m > 1.3
FLOOR_INV_SQ = 10 ** 8               # s >= 1e-4 * m  <=>  V >= S1^2 / 1e8


def ref_sums(ref_counts):
    assert len(ref_counts) == K_REF
    s1 = sum(int(n) for n in ref_counts)
    s2 = sum(int(n) * int(n) for n in ref_counts)
    return s1, s2


def z_rhs(s1, s2, k=K_REF):
    """9 * max(1e8 * V, S1^2): the right-hand side of the squared z-test, fixed at calibration."""
    v = k * s2 - s1 * s1
    return ZTHR_NUM * ZTHR_NUM * max(FLOOR_INV_SQ * v, s1 * s1)


def passes(n, s1, a, k=K_REF):
    """Both tests for a window count n, given S1 and a = z_rhs(S1, S2)."""
    e = k * n - s1
    return e > 0 and FLOOR_INV_SQ * e * e > a and RISE_DEN * k * n > RISE_NUM * s1


def threshold_search(s1, s2, nmax, k=K_REF):
    """Smallest n in [0, nmax] that passes, or nmax + 1 if none does. Binary search over [lo, hi), the same loop as the RTL:
    while lo < hi: mid = (lo + hi) >> 1; if passes(mid): hi = mid else lo = mid + 1.  Returns (T, number of iterations)."""
    a = z_rhs(s1, s2, k)
    lo, hi, it = 0, nmax + 1, 0
    while lo < hi:
        mid = (lo + hi) >> 1
        if passes(mid, s1, a, k):
            hi = mid
        else:
            lo = mid + 1
        it += 1
    return lo, it


def alarm(n, t):
    return int(n) >= t


class Detector:
    """Window-level behaviour: the first K_REF windows after start() are the reference, then one alarm decision per window."""

    def __init__(self, nmax):
        self.nmax = nmax
        self.ref, self.t = [], None

    def start(self):
        self.ref, self.t = [], None

    def window(self, n):
        """Feed one window count. Returns None while recording the reference, else the alarm bit."""
        if self.t is None:
            self.ref.append(int(n))
            if len(self.ref) == K_REF:
                self.t = threshold_search(*ref_sums(self.ref), self.nmax)[0]
            return None
        return alarm(n, self.t)
