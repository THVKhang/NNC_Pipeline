"""cocotb testbench for cc_trip_counter.

All expected values come from the specification text (loop counter j):
  q starts at 0, each cycle with en_i=1 steps one iteration:
      q = (q == bound_i) ? 0 : (q + delta_i) mod 2^Width
  last_o = (q_o == bound_i)          (combinational, same cycle)
  trip_o = en_i & last_o             (combinational, same cycle)
  rst_ni is asynchronous, active low, q_o = 0 during / after reset.
clr_i has no rule in the plan, so it is always driven 0.
"""

import cocotb
from cocotb.triggers import FallingEdge, ReadOnly

from nnc_cocotb import *

try:
    WIDTH = int(PARAMS.get("Width", 4)) if PARAMS else 4
except Exception:  # pragma: no cover - defensive
    WIDTH = 4
MASK = (1 << WIDTH) - 1


# ---------------------------------------------------------------------------
# Reference model (from the specification text only)
# ---------------------------------------------------------------------------
class TripCounterModel:
    """Loop counter j: for (j = 0; j <= bound; j += delta)."""

    def __init__(self):
        self.q = 0

    def reset(self):
        self.q = 0

    def last(self, bound):
        return 1 if self.q == bound else 0

    def trip(self, en, bound):
        return 1 if (en and self.q == bound) else 0

    def step(self, en, delta, bound):
        if en:
            if self.q == bound:
                self.q = 0
            else:
                self.q = (self.q + delta) & MASK


# ---------------------------------------------------------------------------
# Driver / monitor
# ---------------------------------------------------------------------------
class TripCounterDriver:
    """Drives inputs at the falling edge and samples outputs mid-cycle."""

    def __init__(self, dut):
        self.dut = dut
        self.delta = 0
        self.bound = 0
        self.clk = dut.clk_i

    def idle(self, delta, bound):
        return {"clr_i": 0, "en_i": 0, "delta_i": delta, "bound_i": bound}

    async def reset(self, cycles, delta, bound):
        self.delta = delta
        self.bound = bound
        self.dut.clr_i.value = 0
        self.dut.en_i.value = 0
        self.dut.delta_i.value = delta
        self.dut.bound_i.value = bound
        await reset_dut(self.dut, cycles=cycles, idle=self.idle(delta, bound))
        # keep configuration driven (in case helper idles other values)
        self.dut.clr_i.value = 0
        self.dut.delta_i.value = delta
        self.dut.bound_i.value = bound

    async def sample_now(self):
        """Wait for settled values in the current timestep, return outputs."""
        await ReadOnly()
        return (val(self.dut.q_o), val(self.dut.last_o), val(self.dut.trip_o))

    async def cycle(self, en):
        """Drive en_i for one cycle; return (q, last, trip) seen in that cycle.

        Must be called right after a falling edge; returns at the next one.
        """
        self.dut.en_i.value = 1 if en else 0
        self.dut.clr_i.value = 0
        obs = await self.sample_now()
        await FallingEdge(self.clk)
        return obs

    async def async_reset(self, hold_cycles, en=0):
        """Assert rst_ni mid-cycle (between clock edges), check q_o=0 at once
        and in every held cycle, then release at a falling edge."""
        self.dut.en_i.value = 1 if en else 0
        self.dut.rst_ni.value = 0
        q, _, _ = await self.sample_now()
        assert q == 0, f"CHK-006: q_o=0 immediately after async rst_ni=0 got {q}"
        await FallingEdge(self.clk)
        for i in range(hold_cycles):
            q, _, _ = await self.sample_now()
            assert q == 0, f"CHK-006: q_o=0 while rst_ni=0 (cycle {i}) got {q}"
            await FallingEdge(self.clk)
        self.dut.rst_ni.value = 1


class Scoreboard:
    """Compares one observed cycle against the model and checks invariants."""

    def __init__(self, tag):
        self.tag = tag
        self.model = TripCounterModel()
        self.trips = 0
        self.en_count = 0
        self.prev = None  # (q, en, delta, last, trip)

    def check(self, obs, en, delta, bound, cyc):
        q, last, trip = obs
        m = self.model
        assert q is not None and last is not None and trip is not None, \
            f"{self.tag}: outputs must be known in cycle {cyc} got q={q} last={last} trip={trip}"
        # step-based assertion checks against the previous cycle
        if self.prev is not None:
            pq, pen, pdelta, plast, ptrip = self.prev
            if ptrip:
                assert q == 0, f"CHK-003: q_o=0 in cycle after trip (cycle {cyc}) got {q}"
            if pen and not plast:
                exp = (pq + pdelta) & MASK
                assert q == exp, f"CHK-004: q_o={exp} after step from {pq} (cycle {cyc}) got {q}"
            if not pen:
                assert q == pq, f"CHK-005: q_o holds {pq} when en_i=0 (cycle {cyc}) got {q}"
        assert q == m.q, f"{self.tag}: q_o={m.q} by reference model (cycle {cyc}) got {q}"
        exp_last = 1 if q == bound else 0
        assert last == exp_last, \
            f"CHK-001: last_o={exp_last} for q_o={q} bound_i={bound} (cycle {cyc}) got {last}"
        exp_trip = 1 if (en and last) else 0
        assert trip == exp_trip, \
            f"CHK-002: trip_o={exp_trip} for en_i={en} last_o={last} (cycle {cyc}) got {trip}"
        if not en:
            assert trip == 0, f"CHK-005: trip_o=0 when en_i=0 (cycle {cyc}) got {trip}"
        assert trip == m.trip(en, bound), \
            f"{self.tag}: trip_o={m.trip(en, bound)} by model (cycle {cyc}) got {trip}"
        assert q <= bound, f"{self.tag}: q_o never above bound_i={bound} (cycle {cyc}) got {q}"
        self.trips += trip
        self.en_count += 1 if en else 0
        self.prev = (q, 1 if en else 0, delta, last, trip)
        m.step(en, delta, bound)

    def reset(self):
        self.model.reset()
        self.prev = None


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_chk_007_basic_loop(dut):
    """CHK-007: basic loop with en_i always high, several trips (delta=1, bound=3)."""
    start_clock(dut)
    drv = TripCounterDriver(dut)
    sb = Scoreboard("CHK-007")
    delta, bound = 1, 3
    await drv.reset(2, delta, bound)
    expected_q = [0, 1, 2, 3] * 3
    seen_q = []
    trip_cycles = []
    for i in range(12):
        obs = await drv.cycle(1)
        sb.check(obs, 1, delta, bound, i)
        q, last, trip = obs
        seen_q.append(q)
        assert last == (1 if q == 3 else 0), f"CHK-007: last_o=1 only when q_o=3 (cycle {i}) got last={last} q={q}"
        assert trip == (1 if q == 3 else 0), f"CHK-007: trip_o=1 only when q_o=3 (cycle {i}) got trip={trip} q={q}"
        if trip:
            trip_cycles.append(i)
    obs = await drv.cycle(0)
    sb.check(obs, 0, delta, bound, 12)
    seen_q.append(obs[0])
    assert seen_q == expected_q + [0], f"CHK-007: q_o sequence {expected_q + [0]} got {seen_q}"
    assert trip_cycles == [3, 7, 11], f"CHK-007: trip_o pulses at cycles [3, 7, 11] got {trip_cycles}"


@cocotb.test()
async def test_chk_008_random_en_gaps(dut):
    """CHK-008: random en_i gaps step exactly one iteration per en_i=1 (delta=2, bound=6)."""
    start_clock(dut)
    r = rng("chk_008")
    drv = TripCounterDriver(dut)
    sb = Scoreboard("CHK-008")
    delta, bound = 2, 6
    await drv.reset(2, delta, bound)
    forced_gap_done = False
    force_zero = 0
    gap_len_at_6 = 0
    max_gap_at_6 = 0
    for i in range(200):
        if force_zero > 0:
            en = 0
            force_zero -= 1
        elif not forced_gap_done and sb.model.q == 6 and i > 10:
            en = 0
            force_zero = r.randint(3, 5) - 1
            forced_gap_done = True
        else:
            en = 1 if r.random() < 0.5 else 0
        obs = await drv.cycle(en)
        q, last, trip = obs
        prev_q = sb.prev[0] if sb.prev is not None else None
        sb.check(obs, en, delta, bound, i)
        assert q in (0, 2, 4, 6), f"CHK-008: q_o in {{0,2,4,6}} (cycle {i}) got {q}"
        if q == 6 and not en:
            assert last == 1 and trip == 0, \
                f"CHK-008: last_o=1 trip_o=0 while q_o=6 en_i=0 (cycle {i}) got last={last} trip={trip}"
            if prev_q == 6 and gap_len_at_6 > 0:
                gap_len_at_6 += 1
            else:
                gap_len_at_6 = 1
            max_gap_at_6 = max(max_gap_at_6, gap_len_at_6)
        else:
            gap_len_at_6 = 0
        if trip:
            assert en == 1 and q == 6, f"CHK-008: trip_o only with en_i=1 and q_o=6 (cycle {i}) got en={en} q={q}"
    assert max_gap_at_6 >= 3, f"CHK-008: at least one run of 3+ en_i=0 cycles with q_o=6 got {max_gap_at_6}"
    assert sb.trips == sb.en_count // 4, \
        f"CHK-008: trip count {sb.en_count // 4} (= {sb.en_count} en cycles / 4) got {sb.trips}"


@cocotb.test()
async def test_chk_009_loop_tracking(dut):
    """CHK-009: loop tracking with delta_i=incr and bound_i=(N-1)*incr for several settings."""
    start_clock(dut)
    drv = TripCounterDriver(dut)
    settings = [(2, 4), (3, 5), (5, 4), (1, 16), (0, 1), (4, 1)]
    dut.rst_ni.value = 1
    for incr, n in settings:
        bound = (n - 1) * incr
        if bound > MASK or incr > MASK:
            not_verifiable(dut, "CHK-009",
                           f"setting incr={incr} N={n} does not fit Width={WIDTH} of this run")
            continue
        sb = Scoreboard(f"CHK-009[incr={incr},N={n}]")
        await drv.reset(1, incr, bound)
        expected = [(k * incr) & MASK for k in range(n)] * 2
        seen = []
        trip_at = []
        for i in range(2 * n):
            obs = await drv.cycle(1)
            sb.check(obs, 1, incr, bound, i)
            q, last, trip = obs
            seen.append(q)
            assert last == (1 if q == bound else 0), \
                f"CHK-009: last_o=1 only when q_o={bound} (incr={incr},N={n},cycle {i}) got last={last} q={q}"
            if trip:
                trip_at.append(i + 1)
        obs = await drv.cycle(0)
        sb.check(obs, 0, incr, bound, 2 * n)
        assert obs[0] == 0, f"CHK-009: q_o=0 after 2 loops (incr={incr},N={n}) got {obs[0]}"
        assert seen == expected, f"CHK-009: q_o sequence {expected} (incr={incr},N={n}) got {seen}"
        exp_trips = list(range(1, 2 * n + 1)) if n == 1 else [n, 2 * n]
        exp_trips = [n, 2 * n] if n != 1 else [1, 2]
        assert trip_at == exp_trips, \
            f"CHK-009: trip_o on en_i cycles {exp_trips} (incr={incr},N={n}) got {trip_at}"


@cocotb.test()
async def test_chk_010_reset_mid_loop(dut):
    """CHK-010, CHK-006: asynchronous reset in the middle of a loop restarts the count at 0."""
    start_clock(dut)
    drv = TripCounterDriver(dut)
    sb = Scoreboard("CHK-010")
    delta, bound = 1, 7
    await drv.reset(2, delta, bound)
    for i in range(5):
        obs = await drv.cycle(1)
        sb.check(obs, 1, delta, bound, i)
    q, _, _ = await drv.sample_now()
    assert q == 5, f"CHK-010: q_o=5 after 5 counted cycles got {q}"
    await FallingEdge(dut.clk_i)
    # the extra sampled cycle above kept en_i=1, so the counter moved once more
    sb.model.step(1, delta, bound)
    sb.prev = None
    await drv.async_reset(2, en=1)
    sb.reset()
    seen = []
    trips = []
    for i in range(9):
        obs = await drv.cycle(1)
        sb.check(obs, 1, delta, bound, 100 + i)
        seen.append(obs[0])
        if obs[2]:
            trips.append(i)
        if i == 0:
            assert obs[0] == 0, f"CHK-006: q_o=0 at first edge after rst_ni release got {obs[0]}"
    exp = [0, 1, 2, 3, 4, 5, 6, 7, 0]
    assert seen == exp, f"CHK-010: q_o sequence {exp} after reset got {seen}"
    assert trips == [7], f"CHK-010: trip_o only in the q_o=7 cycle (index 7) got {trips}"


@cocotb.test()
async def test_regression_random(dut):
    """CHK-001, CHK-002, CHK-003, CHK-004, CHK-005, CHK-006: random legal loop traffic vs model."""
    start_clock(dut)
    r = rng("regression")
    drv = TripCounterDriver(dut)
    sb = Scoreboard("REGRESSION")
    total_trips = 0
    cyc = 0
    for cfg in range(30):
        # legal setting: bound is reached exactly, bound = (N-1)*incr <= MASK
        incr = r.randint(0, MASK)
        if incr == 0:
            n = 1
        else:
            n = r.randint(1, MASK // incr + 1)
        bound = (n - 1) * incr
        await drv.reset(r.randint(1, 3), incr, bound)
        sb.reset()
        p_en = r.choice([0.2, 0.5, 0.8, 1.0])
        length = r.randint(20, 80)
        reset_at = r.randint(5, length - 1) if r.random() < 0.3 else -1
        for i in range(length):
            if i == reset_at:
                await drv.async_reset(r.randint(1, 2), en=r.randint(0, 1))
                sb.reset()
            en = 1 if r.random() < p_en else 0
            obs = await drv.cycle(en)
            sb.check(obs, en, incr, bound, cyc)
            cyc += 1
        total_trips += sb.trips
        sb.trips = 0
    assert total_trips > 0, f"REGRESSION: at least one trip in random traffic got {total_trips}"
