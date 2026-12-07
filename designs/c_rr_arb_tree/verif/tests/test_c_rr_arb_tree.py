"""cocotb 2.1 testbench for cc_rr_arb_tree.

Covers CHK-005 .. CHK-010 and a broad random regression (test_regression_random)
that exercises the SVA checks CHK-001 .. CHK-004.

Timing model used everywhere:
  * inputs are driven right after a falling edge of clk_i,
  * outputs are sampled later in the same low phase (Timer + ReadOnly), i.e. the
    values the next rising edge sees,
  * then the rising edge (state update) and the next falling edge follow.
"""
import random

import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, Timer, ReadOnly

try:  # cocotb >= 2.0
    from cocotb.simtime import get_sim_time
except ImportError:  # pragma: no cover
    from cocotb.utils import get_sim_time

from nnc_cocotb import *  # noqa: F401,F403


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
class Cfg:
    def __init__(self):
        p = PARAMS if isinstance(PARAMS, dict) else {}

        def g(name, default):
            try:
                return int(p.get(name, default))
            except Exception:
                return default

        self.N = g("NumIn", 64)
        self.DW = g("DataWidth", 32)
        self.EXT = g("ExtPrio", 0)
        self.AXI = g("AxiVldRdy", 0)
        self.LOCK = g("LockIn", 0)
        self.FAIR = g("FairArb", 1)
        self.IDXW = max(1, (self.N - 1).bit_length())
        self.ALL = (1 << self.N) - 1
        self.DMASK = (1 << self.DW) - 1


def mask_of(idxs):
    m = 0
    for k in idxs:
        m |= 1 << k
    return m


def succ(x, S):
    """Next higher element of S after x, wrapping to the lowest element."""
    hi = [k for k in S if k > x]
    return min(hi) if hi else min(S)


def popcount(x):
    return bin(x).count("1")


def lowest_bit(x):
    return (x & -x).bit_length() - 1


# --------------------------------------------------------------------------
# Snapshot of one cycle (inputs as driven, outputs as sampled before the edge)
# --------------------------------------------------------------------------
class Snap:
    __slots__ = ("req_i", "data_i", "gnt_i", "clr_i", "rr_i",
                 "req_o", "gnt_o", "idx_o", "data_o")

    @property
    def hs(self):
        return self.req_o == 1 and self.gnt_i == 1


# --------------------------------------------------------------------------
# Reference model (from the specification text + plan assumptions)
# --------------------------------------------------------------------------
class RefModel:
    """Priority state model.

    * state rr (0 after reset / clr_i), or rr_i when ExtPrio=1
    * if the input with index rr requests, it is selected; otherwise the
      choice is unspecified (only legality is checked)
    * state advances only on a handshake (req_o & gnt_i at a rising edge):
      FairArb=1 -> next higher requesting index, else wrap to lowest
      requesting index <= rr; FairArb=0 -> rr+1 modulo NumIn
    * LockIn=1: a stalled decision (req_o & !gnt_i) is held until handshake
    """

    def __init__(self, cfg):
        self.c = cfg
        self.reset()

    def reset(self):
        self.rr = 0
        self.lock = False
        self.lock_idx = None
        self.lock_req = 0

    def fair_next(self, rr, req):
        up = req >> (rr + 1)
        if up:
            return rr + 1 + lowest_bit(up)
        low = req & ((1 << (rr + 1)) - 1)
        if low:
            return lowest_bit(low)
        return rr

    def predict(self, s):
        if self.c.LOCK and self.lock:
            return self.lock_idx
        p = s.rr_i if self.c.EXT else self.rr
        if p is not None and p < self.c.N and (s.req_i >> p) & 1:
            return p
        return None

    def edge(self, s):
        c = self.c
        req_d = self.lock_req if (c.LOCK and self.lock) else s.req_i
        new_lock = bool(c.LOCK) and s.req_o == 1 and s.gnt_i == 0
        if new_lock and not self.lock:
            self.lock_idx = s.idx_o
            self.lock_req = req_d
        if s.clr_i:
            self.rr = 0
            self.lock = False
            return
        if not c.EXT and s.hs:
            if c.FAIR:
                self.rr = self.fair_next(self.rr, req_d)
            else:
                self.rr = 0 if self.rr == c.N - 1 else self.rr + 1
        self.lock = new_lock


# --------------------------------------------------------------------------
# Requester model: N sources that follow the non-AXI req/gnt rule
# (req_i[k] stays high until gnt_o[k]=1), plus starvation tracking (CHK-004)
# --------------------------------------------------------------------------
class Sources:
    def __init__(self, cfg, r, p_new=0.3, p_again=0.4, check_starve=True):
        self.c = cfg
        self.r = r
        self.p_new = p_new
        self.p_again = p_again
        self.check_starve = check_starve
        self.pending = [False] * cfg.N
        self.words = [0] * cfg.N
        self.age = [None] * cfg.N
        self.grants = [0] * cfg.N

    def _start(self, k):
        self.pending[k] = True
        self.words[k] = self.r.getrandbits(self.c.DW)
        self.age[k] = 0

    def gen(self):
        for k in range(self.c.N):
            if not self.pending[k] and self.r.random() < self.p_new:
                self._start(k)
        req = 0
        data = 0
        for k in range(self.c.N):
            if self.pending[k]:
                req |= 1 << k
            data |= (self.words[k] & self.c.DMASK) << (k * self.c.DW)
        return req, data

    def after_edge(self, s):
        N = self.c.N
        if s.clr_i:
            # CHK-004 precondition requires clr_i=0 throughout: stop tracking
            self.age = [None] * N
        if not s.hs:
            return
        k = s.idx_o
        assert k is not None and k < N and self.pending[k], \
            f"CHK-001: grant must go to a pending requester, got idx_o={k}"
        for j in range(N):
            if self.pending[j] and self.age[j] is not None:
                self.age[j] += 1
        if self.check_starve and self.age[k] is not None:
            assert self.age[k] <= N, \
                f"CHK-004: input {k} granted within {N} handshakes, got after {self.age[k]}"
        self.grants[k] += 1
        self.pending[k] = False
        self.age[k] = None
        if self.check_starve:
            for j in range(N):
                if self.pending[j] and self.age[j] is not None:
                    assert self.age[j] < N, \
                        f"CHK-004: input {j} still not granted after {self.age[j]} handshakes"
        if self.r.random() < self.p_again:
            self._start(k)  # stays high: new request


# --------------------------------------------------------------------------
# Bench (driver + sampler + scoreboard)
# --------------------------------------------------------------------------
def _clk(dut):
    try:
        if isinstance(CLOCK, str):
            return getattr(dut, CLOCK)
    except Exception:
        pass
    return dut.clk_i


class Bench:
    def __init__(self, dut, tag):
        self.dut = dut
        self.tag = tag
        self.c = Cfg()
        self.clk = _clk(dut)
        self.half = None
        self.q = 1
        self.model = RefModel(self.c)
        self._zero()

    def _zero(self):
        self.req = 0
        self.data = 0
        self.gnt = 0
        self.clr = 0
        self.rr = 0

    async def start(self):
        start_clock(self.dut)
        await FallingEdge(self.clk)
        t0 = int(get_sim_time(unit="step"))
        await RisingEdge(self.clk)
        t1 = int(get_sim_time(unit="step"))
        self.half = max(1, t1 - t0)
        self.q = max(1, self.half // 4)
        await self.reset()

    @property
    def pre(self):
        """Delay after a falling edge that lands just before the rising edge."""
        return self.half - 1 if self.half >= 2 else self.q

    async def reset(self):
        await reset_dut(self.dut, cycles=5)
        self._zero()
        self.model.reset()

    def drive(self, req=None, data=None, gnt=None, clr=None, rr=None):
        d = self.dut
        if req is not None:
            self.req = req
            d.req_i.value = req
        if data is not None:
            self.data = data
            d.data_i.value = data
        if gnt is not None:
            self.gnt = int(gnt)
            d.gnt_i.value = int(gnt)
        if clr is not None:
            self.clr = int(clr)
            d.clr_i.value = int(clr)
        if rr is not None:
            self.rr = rr
            d.rr_i.value = rr

    def snap(self):
        s = Snap()
        s.req_i, s.data_i, s.gnt_i, s.clr_i, s.rr_i = (
            self.req, self.data, self.gnt, self.clr, self.rr)
        s.req_o = val(self.dut.req_o)
        s.gnt_o = val(self.dut.gnt_o)
        s.idx_o = val(self.dut.idx_o)
        s.data_o = val(self.dut.data_o)
        return s

    async def sample(self, delay=None):
        await Timer(delay if delay else self.q, unit="step")
        await ReadOnly()
        return self.snap()

    async def clock(self):
        await RisingEdge(self.clk)
        await FallingEdge(self.clk)

    def word(self, data, k):
        return (data >> (k * self.c.DW)) & self.c.DMASK

    def check(self, s):
        c = self.c
        if s.req_i:
            assert s.req_o == 1, f"CHK-001: req_o=1 when req_i!=0, got req_o={s.req_o}"
            assert s.idx_o is not None and s.idx_o < c.N and (s.req_i >> s.idx_o) & 1, \
                f"CHK-001: req_i[idx_o]=1, got idx_o={s.idx_o} req_i={s.req_i:#x}"
        else:
            assert s.req_o == 0, f"CHK-001: req_o=0 when req_i==0, got {s.req_o}"
        if s.req_o == 1:
            exp = self.word(s.data_i, s.idx_o)
            assert s.data_o == exp, \
                f"CHK-002: data_o={exp:#x} (input {s.idx_o}), got {s.data_o}"
        if s.req_o == 1 and s.gnt_i == 1:
            assert s.gnt_o == (1 << s.idx_o), \
                f"CHK-003: gnt_o one-hot at idx_o={s.idx_o}, got {s.gnt_o}"
        elif not c.AXI:
            assert s.gnt_o == 0, f"CHK-003: gnt_o=0 without handshake, got {s.gnt_o}"
        exp_idx = self.model.predict(s)
        if exp_idx is not None:
            assert s.idx_o == exp_idx, \
                f"{self.tag}: idx_o={exp_idx} (highest-priority requester), got {s.idx_o}"

    async def step(self, src=None):
        s = await self.sample()
        self.check(s)
        self.model.edge(s)
        if src is not None:
            src.after_edge(s)
        await self.clock()
        return s


def distinct_words(c, r):
    if c.DW < 30 and (1 << c.DW) < c.N:
        return [r.getrandbits(c.DW) for _ in range(c.N)]
    return r.sample(range(1 << c.DW), c.N)


def pack(c, words):
    d = 0
    for k, w in enumerate(words):
        d |= (w & c.DMASK) << (k * c.DW)
    return d


# --------------------------------------------------------------------------
# CHK-005
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_005_full_load_rotation(dut):
    """CHK-005: full-load round robin rotation, posedge-only state changes."""
    b = Bench(dut, "CHK-005")
    await b.start()
    c = b.c
    if c.EXT:
        not_verifiable(dut, "CHK-005", "ExtPrio=1: priority comes from rr_i, internal rotation not present")
        return
    r = rng("chk005")
    b.drive(req=c.ALL, data=pack(c, distinct_words(c, r)), gnt=1, clr=0, rr=0)
    total = 2 * c.N + 2
    counts = [0] * c.N
    prev_fall = None
    for cyc in range(total):
        s = await b.sample(b.pre)
        b.check(s)
        exp = cyc % c.N
        assert s.idx_o == exp, f"CHK-005: idx_o={exp} at edge {cyc}, got {s.idx_o}"
        assert s.gnt_o == (1 << exp), f"CHK-005: gnt_o=one-hot({exp}), got {s.gnt_o}"
        if prev_fall is not None:
            assert prev_fall == s.idx_o, \
                f"CHK-005: idx_o at falling edge ({prev_fall}) equals value before rising edge, got {s.idx_o}"
        if cyc < 2 * c.N:
            counts[s.idx_o] += 1
        b.model.edge(s)
        await b.clock()
        prev_fall = val(dut.idx_o)
    bad = [k for k in range(c.N) if counts[k] != 2]
    assert not bad, f"CHK-005: each input granted exactly twice in {2 * c.N} cycles, got bad inputs {bad[:8]}"
    b.drive(gnt=0)
    held = total % c.N
    for i in range(5):
        s = await b.sample(b.pre)
        b.check(s)
        assert s.idx_o == held, f"CHK-005: idx_o held at {held} with gnt_i=0, got {s.idx_o}"
        assert s.gnt_o == 0, f"CHK-005: gnt_o=0 with gnt_i=0, got {s.gnt_o}"
        assert prev_fall == s.idx_o, f"CHK-005: idx_o stable between edges ({prev_fall}), got {s.idx_o}"
        b.model.edge(s)
        await b.clock()
        prev_fall = val(dut.idx_o)


# --------------------------------------------------------------------------
# CHK-006
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_006_fair_jump_wrap(dut):
    """CHK-006: FairArb jump to next higher request and wrap."""
    b = Bench(dut, "CHK-006")
    await b.start()
    c = b.c
    if c.EXT or not c.FAIR:
        not_verifiable(dut, "CHK-006", f"needs ExtPrio=0 and FairArb=1, this run has ExtPrio={c.EXT} FairArb={c.FAIR}")
        return
    if c.N > 40:
        a, bb, cc, f = 3, 10, 40, 5
    elif c.N >= 5:
        a, bb, cc, f = 0, 1, c.N - 1, 2
    else:
        not_verifiable(dut, "CHK-006", f"NumIn={c.N} too small for the request pattern")
        return
    A = [a, bb, cc]
    r = rng("chk006")
    b.drive(req=mask_of(A), data=pack(c, distinct_words(c, r)), gnt=1, clr=0, rr=0)
    grants = []
    for _ in range(12):
        s = await b.step()
        assert s.hs, f"CHK-006: handshake every cycle (gnt_i=1), got req_o={s.req_o}"
        assert s.idx_o in A, f"CHK-006: grant in {A}, got {s.idx_o}"
        grants.append(s.idx_o)
    for i in range(1, len(grants) - 1):
        assert grants[i + 1] == succ(grants[i], A), \
            f"CHK-006: after {grants[i]} next grant {succ(grants[i], A)}, got {grants[i + 1]} (seq {grants})"
    # Phase B
    b.drive(req=1 << f)
    for _ in range(4):
        s = await b.step()
        assert s.idx_o == f and s.gnt_o == (1 << f), \
            f"CHK-006: single request {f} granted every cycle, got idx_o={s.idx_o} gnt_o={s.gnt_o}"
    # Phase C
    b.drive(req=mask_of(A))
    found = False
    for _ in range(8):
        s = await b.step()
        if s.idx_o == cc:
            found = True
            break
    assert found, f"CHK-006: idx_o reaches {cc} with req {A}, got no such cycle"
    b.drive(req=mask_of([a, f, cc]))
    seq = []
    for _ in range(3):
        s = await b.step()
        seq.append(s.idx_o)
    assert seq == [a, f, cc], f"CHK-006: grants after {cc} are {[a, f, cc]}, got {seq}"


# --------------------------------------------------------------------------
# CHK-007
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_007_fair_subset(dut):
    """CHK-007: fair throughput among random subsets of inputs."""
    b = Bench(dut, "CHK-007")
    await b.start()
    c = b.c
    if c.EXT or not c.FAIR:
        not_verifiable(dut, "CHK-007", f"needs ExtPrio=0 and FairArb=1, this run has ExtPrio={c.EXT} FairArb={c.FAIR}")
        return
    r = rng("chk007")
    for w in range(20):
        size = min(c.N, r.choice([1, 2, 3, r.randint(1, c.N), r.randint(1, c.N)]))
        S = sorted(r.sample(range(c.N), size))
        target = 4 * size + 1
        b.drive(req=mask_of(S), data=pack(c, [r.getrandbits(c.DW) for _ in range(c.N)]), clr=0)
        hs = []
        for _ in range(20 * target + 100):
            b.drive(gnt=1 if r.random() < 0.5 else 0)
            s = await b.step()
            if s.hs:
                assert s.idx_o in S, f"CHK-007: window {w} grant inside {S}, got {s.idx_o}"
                hs.append(s.idx_o)
                if len(hs) >= target:
                    break
        assert len(hs) >= target, f"CHK-007: window {w} {target} handshakes, got {len(hs)}"
        for i in range(1, len(hs) - 1):
            assert hs[i + 1] == succ(hs[i], S), \
                f"CHK-007: window {w} S={S}: after {hs[i]} expected {succ(hs[i], S)}, got {hs[i + 1]}"
        for blk in range(1, len(hs) - size + 1, size):
            chunk = hs[blk:blk + size]
            assert sorted(chunk) == S, f"CHK-007: window {w} block grants each of {S} once, got {chunk}"
        # drain legally: requests drop only after their grant
        pending = set(S)
        pending.discard(hs[-1])
        for _ in range(40 * c.N + 100):
            if not pending:
                break
            b.drive(req=mask_of(pending), gnt=1 if r.random() < 0.5 else 0)
            s = await b.step()
            if s.hs:
                assert s.idx_o in pending, f"CHK-007: drain grant in {sorted(pending)}, got {s.idx_o}"
                pending.discard(s.idx_o)
        assert not pending, f"CHK-007: drain completes, got still pending {sorted(pending)}"
        b.drive(req=0)


# --------------------------------------------------------------------------
# CHK-008
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_008_rr_ignored(dut):
    """CHK-008: rr_i has no effect when ExtPrio=0."""
    b = Bench(dut, "CHK-008")
    await b.start()
    c = b.c
    if c.EXT:
        not_verifiable(dut, "CHK-008", "ExtPrio=1 in this run: rr_i is used by design")
        return
    seed = rng("chk008").getrandbits(32)
    q = b.q

    async def run(with_rr):
        await b.reset()
        src = Sources(c, random.Random(seed), p_new=0.2, p_again=0.3)
        gr = random.Random(seed + 1)
        rrr = random.Random(seed + 2)
        trace = []
        for _ in range(500):
            req, data = src.gen()
            gnt = 1 if gr.random() < 0.6 else 0
            b.drive(req=req, data=data, gnt=gnt, clr=0,
                    rr=rrr.getrandbits(c.IDXW) if with_rr else 0)
            await Timer(q, unit="step")
            if with_rr:
                b.drive(rr=rrr.getrandbits(c.IDXW))  # mid-cycle change
            s = await b.sample(q)
            b.check(s)
            trace.append((s.idx_o, s.gnt_o, s.req_o, s.data_o))
            b.model.edge(s)
            src.after_edge(s)
            await RisingEdge(b.clk)
            if with_rr:
                await Timer(1, unit="step")
                b.drive(rr=rrr.getrandbits(c.IDXW))  # change in high phase
            await FallingEdge(b.clk)
        b.drive(rr=0)
        return trace

    t0 = await run(False)
    t1 = await run(True)
    for i, (x, y) in enumerate(zip(t0, t1)):
        assert x == y, f"CHK-008: cycle {i} outputs (idx,gnt,req,data) {x} independent of rr_i, got {y}"
    assert len(t0) == len(t1) == 500, f"CHK-008: 500 cycles per run, got {len(t0)}/{len(t1)}"


# --------------------------------------------------------------------------
# CHK-009
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_009_async_reset(dut):
    """CHK-009: asynchronous active-low reset of the priority state."""
    b = Bench(dut, "CHK-009")
    await b.start()
    c = b.c
    if c.EXT:
        not_verifiable(dut, "CHK-009", "ExtPrio=1: no internal priority state to reset")
        return
    r = rng("chk009")
    b.drive(req=c.ALL, data=pack(c, distinct_words(c, r)), gnt=1, clr=0, rr=0)
    for _ in range(10):
        await b.step()
    b.drive(gnt=0)
    t_fall = int(get_sim_time(unit="step"))
    s = await b.sample()
    b.check(s)
    assert s.idx_o == 10 % c.N, f"CHK-009: idx_o={10 % c.N} before reset, got {s.idx_o}"
    await Timer(1, unit="step")
    dut.rst_ni.value = 0
    await Timer(b.q, unit="step")
    await ReadOnly()
    now = int(get_sim_time(unit="step"))
    assert now - t_fall < b.half, f"CHK-009: observation before next rising edge, got dt={now - t_fall}"
    v = val(dut.idx_o)
    assert v == 0, f"CHK-009: idx_o=0 immediately after rst_ni falls (no clock edge), got {v}"
    for i in range(2):
        await b.clock()
        await Timer(b.q, unit="step")
        await ReadOnly()
        v = val(dut.idx_o)
        assert v == 0, f"CHK-009: idx_o=0 while rst_ni=0 (cycle {i}), got {v}"
    await Timer(1, unit="step")
    dut.rst_ni.value = 1
    b.drive(gnt=1)
    b.model.reset()
    s = await b.sample()
    b.check(s)
    assert s.idx_o == 0, f"CHK-009: idx_o=0 after reset release, got {s.idx_o}"
    b.model.edge(s)
    await b.clock()
    for i in range(1, 13):
        s = await b.step()
        assert s.idx_o == i % c.N, f"CHK-009: post-reset sequence idx_o={i % c.N}, got {s.idx_o}"


# --------------------------------------------------------------------------
# CHK-010
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_010_sync_clear(dut):
    """CHK-010: synchronous clear (clr_i) of the priority state."""
    b = Bench(dut, "CHK-010")
    await b.start()
    c = b.c
    if c.EXT:
        not_verifiable(dut, "CHK-010", "ExtPrio=1: no internal priority state to clear")
        return
    r = rng("chk010")
    b.drive(req=c.ALL, data=pack(c, distinct_words(c, r)), gnt=1, clr=0, rr=0)
    for _ in range(20):
        await b.step()
    held = 20 % c.N
    b.drive(gnt=0)
    s = await b.step()
    assert s.idx_o == held, f"CHK-010: idx_o={held} before clear, got {s.idx_o}"

    async def clear_pulse(expect_before):
        # we are at a falling edge; next rising edge, then raise clr_i shortly after
        await RisingEdge(b.clk)
        await Timer(b.q, unit="step")
        b.drive(clr=1)
        await Timer(b.q, unit="step")
        await ReadOnly()
        v = val(dut.idx_o)
        assert v == expect_before, f"CHK-010: idx_o={expect_before} right after clr_i rises (no async effect), got {v}"
        await FallingEdge(b.clk)
        s1 = await b.sample(b.pre)
        b.check(s1)
        assert s1.idx_o == expect_before, \
            f"CHK-010: idx_o={expect_before} just before the clear edge, got {s1.idx_o}"
        b.model.edge(s1)
        await RisingEdge(b.clk)
        await Timer(b.q, unit="step")
        b.drive(clr=0)
        await Timer(b.q, unit="step")
        await ReadOnly()
        v = val(dut.idx_o)
        assert v == 0, f"CHK-010: idx_o=0 right after the clear edge, got {v}"
        await FallingEdge(b.clk)

    # extra un-sampled edge with gnt_i=0 (model: same inputs, no handshake)
    b.model.edge(s)
    await clear_pulse(held)
    s = await b.sample()
    b.check(s)
    assert s.idx_o == 0, f"CHK-010: idx_o=0 after clear, got {s.idx_o}"
    b.model.edge(s)
    await b.clock()

    # second clear with gnt_i=1 at the clear edge
    b.drive(gnt=1)
    for i in range(7):
        s = await b.step()
        assert s.idx_o == i % c.N, f"CHK-010: grant sequence idx_o={i % c.N}, got {s.idx_o}"
    s = await b.sample()
    b.check(s)
    assert s.idx_o == 7 % c.N, f"CHK-010: idx_o={7 % c.N}, got {s.idx_o}"
    b.model.edge(s)  # handshake at the coming edge -> 8
    await clear_pulse(8 % c.N)
    for i in range(12):
        s = await b.step()
        assert s.idx_o == i % c.N, f"CHK-010: grants after clear go 0,1,2.. expected {i % c.N}, got {s.idx_o}"


# --------------------------------------------------------------------------
# Random regression
# --------------------------------------------------------------------------
@cocotb.test()
async def test_regression_random(dut):
    """CHK-001, CHK-002, CHK-003, CHK-004: broad random legal traffic with reference model."""
    b = Bench(dut, "CHK-001")
    await b.start()
    c = b.c
    r = rng("regression")
    src = Sources(c, random.Random(r.getrandbits(32)), check_starve=True)
    if c.AXI:
        not_verifiable(dut, "CHK-003", "AxiVldRdy=1: gnt_o==0 without req_o is not checked in this run")
    phases = [(0.02, 0.5), (0.1, 0.9), (0.3, 0.2), (0.8, 1.0),
              (0.05, 0.3), (0.5, 0.6), (1.0, 0.7), (0.01, 1.0)]
    ext_ctr = 0
    n_hs = n_multi = n_idle = n_clr = n_stall = 0
    for p_new, p_gnt in phases:
        src.p_new = p_new
        src.p_again = r.choice([0.0, 0.3, 0.8])
        for _ in range(500):
            req, data = src.gen()
            gnt = 1 if r.random() < p_gnt else 0
            clr = 1 if (gnt and r.random() < 0.01) else 0
            rrv = ext_ctr if c.EXT else r.getrandbits(c.IDXW)
            b.drive(req=req, data=data, gnt=gnt, clr=clr, rr=rrv)
            s = await b.sample()
            b.check(s)
            b.model.edge(s)
            src.after_edge(s)
            if s.hs:
                n_hs += 1
                if c.EXT:
                    ext_ctr = (ext_ctr + 1) % c.N
            if s.req_i == 0:
                n_idle += 1
            elif popcount(s.req_i) > 1:
                n_multi += 1
            if s.req_o == 1 and not s.gnt_i:
                n_stall += 1
            n_clr += clr
            await b.clock()
    b.drive(clr=0)
    dut._log.info(f"regression: handshakes={n_hs} multi={n_multi} idle={n_idle} stall={n_stall} clr={n_clr}")
    assert n_hs > 200, f"CHK-001: enough handshakes exercised, got {n_hs}"
    assert n_multi > 100, f"CHK-004: contention exercised, got {n_multi} multi-request cycles"
    assert n_idle > 0, f"CHK-001: idle (req_i==0) cycles exercised, got {n_idle}"
    granted = sum(1 for k in range(c.N) if src.grants[k] > 0)
    assert granted == c.N, f"CHK-004: every input granted at least once, got {granted}/{c.N}"
