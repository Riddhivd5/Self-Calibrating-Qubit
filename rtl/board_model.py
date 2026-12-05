"""
board_model.py -- the UART protocol of rtl/board_top.v and a bit-exact model of its replies, built on the three block models
(discriminator_model, detector_model, recentre_model). Used by rtl/validate_board.py; the command builders and the record parser
are also what a host program needs to talk to the real board.

The record returned by 'R' (74 bytes, little-endian):
    [0] 0x52  [1] status  [2:14] c0i c0q c1i c1q (signed 24)  [14:20] a b c (signed 16)  [20:23] last window count
    [23:27] threshold (0 until the reference is done)  [27:29] windows since 'S'  [29:31] updates since 'C'
    [31:33] eta of the latest point taken  [33:35] clocks of the latest load or update  [35:37] points in the current batch
    [37:43] clocks since reset
    [43] attribution flags (bit 0 latest window decided readout, bit 1 a result exists since 'S', bit 2 overrun,
         bit 3 latest window was a reference window, bit 4 reference complete)
    [44:46] attribution windows since 'S'  [46:49] F  [49:54] T (signed 40)  [54:58] dF (signed)  [58:64] dT (signed)
    [64:74] score (signed 80)
Fields [33:35] and [37:43] are timing measurements; the model returns zeros there and comparisons skip them.
"""
import numpy as np

import attribution_model as am
import detector_model as dt
import discriminator_model as dm
import recentre_model as rm

RECORD_LEN = 74
TIMING_BYTES = list(range(33, 35)) + list(range(37, 43))
LANES = 24


def le(v, n):
    return int(v).__and__((1 << (8 * n)) - 1).to_bytes(n, "little")


def cmd_ping():
    return b"P"


def cmd_config(c0, c1, inv_sig2, prior, eta_quiet, eta_alarm, gated, n_batch):
    """c0, c1: (I, Q) pairs at FRAC 23; inv_sig2, prior at FRAC 16; eta Q0.16."""
    return (b"C" + le(c0[0], 3) + le(c0[1], 3) + le(c1[0], 3) + le(c1[1], 3) + le(inv_sig2, 4) + le(prior, 3)
            + le(eta_quiet, 2) + le(eta_alarm, 2) + le(1 if gated else 0, 1) + le(n_batch, 2))


def cmd_det_start(win_beats):
    return b"S" + le(win_beats, 3)


def cmd_det_data(words):
    return b"D" + le(len(words), 3) + b"".join(le(w, 3) for w in words)


def _points(i, q):
    return b"".join(le(a, 2) + le(b, 2) for a, b in zip(i, q))


def cmd_classify(i, q):
    return b"M" + le(len(i), 2) + _points(i, q)


def cmd_update(i, q):
    return b"U" + le(len(i), 2) + _points(i, q)


def cmd_read():
    return b"R"


def cmd_attr(addr, value):
    """Attribution configuration: addr 0 bias, 1 af, 2 at, 3 window length in shots."""
    return b"A" + le(addr, 1) + le(value, 8)


def attr_config_cmds(coef, shots):
    bias, af, at = coef
    return [cmd_attr(0, bias), cmd_attr(1, af), cmd_attr(2, at), cmd_attr(3, shots)]


def pack_events(bits):
    """Flat 0/1 detection events (length a multiple of 24) -> list of 24-bit beat words, first event in bit 0."""
    w = np.asarray(bits, np.int64).reshape(-1, LANES)
    return [int(v) for v in w @ (1 << np.arange(LANES, dtype=np.int64))]


def unpack_decisions(reply, n):
    return np.unpackbits(np.frombuffer(reply, np.uint8), bitorder="little")[:n]


def parse_record(r):
    assert len(r) == RECORD_LEN and r[0] == 0x52
    u = lambda a, b: int.from_bytes(r[a:b], "little")
    s = lambda a, b: int.from_bytes(r[a:b], "little", signed=True)
    st = r[1]
    return dict(status=st, overflow=st & 1, configured=st >> 1 & 1, ref_done=st >> 2 & 1, armed=st >> 3 & 1, alarm=st >> 4 & 1,
                gated=st >> 5 & 1, overrun=st >> 6 & 1, timed_out=st >> 7 & 1,
                c0=(s(2, 5), s(5, 8)), c1=(s(8, 11), s(11, 14)), coef=(s(14, 16), s(16, 18), s(18, 20)),
                win_count=u(20, 23), threshold=u(23, 27), windows=u(27, 29), updates=u(29, 31), eta_used=u(31, 33),
                update_clocks=u(33, 35), n_seen=u(35, 37), timestamp=u(37, 43),
                attr_readout=r[43] & 1, attr_have=r[43] >> 1 & 1, attr_overrun=r[43] >> 2 & 1, attr_ref=r[43] >> 3 & 1,
                attr_ref_done=r[43] >> 4 & 1, attr_windows=u(44, 46), attr_F=u(46, 49), attr_T=s(49, 54), attr_dF=s(54, 58),
                attr_dT=s(58, 64), attr_score=s(64, 74))


_LAYOUT = None


def _layout():
    global _LAYOUT
    if _LAYOUT is None:
        pairs, anc, _, _ = am.layout()
        _LAYOUT = (pairs, anc)              # only pairs is used
    return _LAYOUT


class BoardModel:
    """Feed one whole command, get the exact reply bytes (timing fields zero)."""

    def __init__(self):
        self.c = ((0, 0), (0, 0))
        self.coef = (0, 0, 0)
        self.inv = self.prior = self.eta_q = self.eta_a = 0
        self.nb, self.gated = 1, 0
        self.configured = self.overflow = self.timed_out = 0
        self.buf, self.updates, self.eta_used = [], 0, 0
        self.win_beats = 0
        self.det, self.acc, self.beat = None, 0, 0
        self.attr_coef, self.attr_n = [0, 0, 0], 0
        self.attr_words = []
        self._clear_attr()
        self._clear_windows()

    def _clear_attr(self):
        self.attr = dict(readout=0, have=0, windows=0, ref=0, F=0, T=0, dF=0, dT=0, score=0)
        self.attr_words, self.attr_k, self.attr_Fs, self.attr_Ts = [], 0, 0, 0

    def _attr_beat(self, word):
        if self.det is None or self.attr_n == 0:
            return
        self.attr_words.append(word)
        if len(self.attr_words) == am.BEATS * self.attr_n:
            w = np.array(self.attr_words, np.int64)
            det = ((w[:, None] >> np.arange(am.LANES)) & 1).reshape(self.attr_n, am.DETS)
            F, T = am.features_int(det, _layout()[0])
            if self.attr_k < am.K_REF:
                self.attr_k += 1
                self.attr_Fs += F
                self.attr_Ts += T
                r = dict(ref=1, dF=0, dT=0, score=0, readout=0)
            else:
                dF, dT = am.K_REF * F - self.attr_Fs, am.K_REF * T - self.attr_Ts
                bias, af, at = self.attr_coef
                sc = bias + af * dF + at * dT
                r = dict(ref=0, dF=dF, dT=dT, score=sc, readout=int(sc >= 0))
            self.attr = dict(r, have=1, windows=self.attr["windows"] + 1, F=F, T=T)
            self.attr_words = []

    def _clear_windows(self):
        self.armed = self.alarm = self.count = self.windows = 0

    @property
    def ref_done(self):
        return int(self.det is not None and self.det.t is not None)

    def status(self):
        return (self.overflow | self.configured << 1 | self.ref_done << 2 | self.armed << 3 | self.alarm << 4
                | self.gated << 5 | self.timed_out << 7)

    def _coefficients(self):
        a, b, _ = rm.logit_coefs(*self.c, self.inv, self.prior)
        self.coef = rm.discriminator_coefs(*self.c)
        self.overflow = int(not all(-(1 << 24) <= x < (1 << 24) for x in (a, b)))

    def eta(self):
        return self.eta_a if (self.gated and self.ref_done and self.alarm) else self.eta_q

    def _beat(self, word):
        self._attr_beat(word)
        self.acc += bin(word).count("1")
        self.beat += 1
        if self.beat == self.win_beats:
            n, self.acc, self.beat = self.acc, 0, 0
            self.count, self.windows = n, self.windows + 1
            if self.det is not None:
                a = self.det.window(n)
                self.armed, self.alarm = int(a is not None), int(bool(a))

    def _point(self, i, q):
        if not self.configured or self.overflow:
            return 0
        self.eta_used = self.eta()
        self.buf.append((i, q))
        if len(self.buf) < self.nb:
            return 0
        p = np.array(self.buf, np.int64)
        self.c = rm.update(p[:, 0], p[:, 1], self.c[0], self.c[1], self.inv, self.prior, self.eta_used)
        self.buf = []
        self.updates += 1
        self._coefficients()
        return 1

    def handle(self, msg):
        k, body = msg[:1], msg[1:]
        u = lambda a, b: int.from_bytes(body[a:b], "little")
        s = lambda a, b: int.from_bytes(body[a:b], "little", signed=True)
        if k == b"P":
            return bytes([0xA5, 0x01])
        if k == b"C":
            if u(24, 26) == 0:
                return b"\xee"
            self.c = ((s(0, 3), s(3, 6)), (s(6, 9), s(9, 12)))
            self.inv, self.prior = u(12, 16) & 0x0FFFFFFF, s(16, 19)
            self.eta_q, self.eta_a, self.gated, self.nb = u(19, 21), u(21, 23), body[23] & 1, u(24, 26)
            self.configured, self.timed_out, self.buf, self.updates, self.eta_used = 1, 0, [], 0, 0
            self._coefficients()
            return bytes([self.status()])
        if k == b"S":
            wb = u(0, 3)
            if wb <= 128 or wb > 699050:
                return b"\xee"
            self.win_beats, self.acc, self.beat = wb, 0, 0
            self.det = dt.Detector(wb * LANES)
            self._clear_windows()
            self._clear_attr()
            return b"\x00"
        if k == b"D":
            n = u(0, 3)
            if n == 0:
                return b"\xee"
            for j in range(n):
                self._beat(u(3 + 3 * j, 6 + 3 * j))
            return bytes([self.status()])
        if k in (b"M", b"U"):
            n = u(0, 2)
            if n == 0:
                return b"\xee"
            pts = np.frombuffer(body[2:2 + 4 * n], "<i2").reshape(n, 2).astype(np.int64)
            if k == b"M":
                bits = dm.classify(pts[:, 0], pts[:, 1], *self.coef)
                return np.packbits(bits, bitorder="little").tobytes()
            done = sum(self._point(int(i), int(q)) for i, q in pts)
            return bytes([self.status(), done & 0xFF])
        if k == b"A":
            addr, v = body[0], int.from_bytes(body[1:9], "little")
            if addr == 0:
                self.attr_coef[0] = v - (1 << 64) if v >> 63 else v
            elif addr < 3:
                v &= 0xFFFFFFFF
                self.attr_coef[addr] = v - (1 << 32) if v >> 31 else v
            elif addr == 3:
                self.attr_n = v & 0xFFFF
            else:
                return b"\xee"
            return bytes([self.status()])
        if k == b"R":
            th = self.det.t if self.ref_done else 0
            f = lambda v, n: le(v, n)
            at = self.attr
            return (b"\x52" + bytes([self.status()]) + b"".join(f(v, 3) for v in (*self.c[0], *self.c[1]))
                    + b"".join(f(v, 2) for v in self.coef) + f(self.count, 3) + f(th, 4) + f(self.windows, 2)
                    + f(self.updates, 2) + f(self.eta_used, 2) + f(0, 2) + f(len(self.buf), 2) + f(0, 6)
                    + bytes([at["readout"] | at["have"] << 1 | at["ref"] << 3 | int(self.attr_k == am.K_REF) << 4])
                    + f(at["windows"], 2) + f(at["F"], 3) + f(at["T"], 5) + f(at["dF"], 4) + f(at["dT"], 6) + f(at["score"], 10))
        return b"\xee"

    def timeout(self):
        """An incomplete command was dropped by the board."""
        self.timed_out = 1
