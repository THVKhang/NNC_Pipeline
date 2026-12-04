"""Coverage-closure tests for picorv32_pcpi_mul (COV-101 .. COV-109).

Handshake used by every multiply here (hold-through-ready, PicoRV32 host role):
pcpi_valid, pcpi_insn, pcpi_rs1 and pcpi_rs2 are driven right after a falling
edge and stay unchanged up to and including the rising edge at which
pcpi_ready=1 is present on the outputs. When pcpi_ready=1 is first seen at a
falling edge (value produced at rising edge i), the driver waits through the
next rising edge (i+1, the edge where the host samples ready) and only then
drops pcpi_valid. pcpi_rd is read while pcpi_ready=1.

Timing model: outputs sampled at a falling edge are the values the DUT produced
at the preceding rising edge; those values are present at the next rising edge.

The edge monitor builds an exact rising-edge view: inputs are read at the rising
edge (they only change at falling edges, so they are stable there) and outputs
are taken from the falling edge just before it (they only change at rising
edges). It checks CHK-001 and CHK-002 and counts pcpi_ready pulses.
"""

import cocotb
from cocotb.triggers import FallingEdge, RisingEdge

from nnc_cocotb import *

import test_c_pcpi_mul as base

MASK32 = base.MASK32
TIMEOUT = base.TIMEOUT
WAIT_DEADLINE = base.WAIT_DEADLINE

# Fixed register fields for the high/low sequences (rdh differs from rs1/rs2)
RS1F = 5
RS2F = 6
RDH = 10
RDL = 11


def expect(op, a, b):
    return base.ref_model(op, a, b)


# --------------------------------------------------------------------------
# Rising-edge monitor: CHK-001, CHK-002, ready pulse count
# --------------------------------------------------------------------------
class EdgeMonitor:
    def __init__(self, dut):
        self.dut = dut
        self.ready_count = 0
        self.errors = []
        self.prev_busy = False
        self.edges = 0

    def _outs(self):
        d = self.dut
        return (val(d.pcpi_wait), val(d.pcpi_ready), val(d.pcpi_wr))

    def _err(self, msg):
        if len(self.errors) < 10:
            self.errors.append(msg)

    def _edge(self, rst, v, wt, ry, wr):
        self.edges += 1
        if rst != 1:
            self.prev_busy = False
            return
        if ry == 1:
            self.ready_count += 1
        if ry != wr:
            self._err(f"CHK-002: pcpi_ready==pcpi_wr at edge {self.edges} got "
                      f"pcpi_ready={ry} pcpi_wr={wr}")
        if self.prev_busy and not (wt == 1 or ry == 1):
            self._err(f"CHK-001: pcpi_wait=1 or pcpi_ready=1 after a busy edge "
                      f"(edge {self.edges}) got pcpi_wait={wt} pcpi_ready={ry}")
        self.prev_busy = (v == 1 and wt == 1 and ry == 0)

    async def run(self):
        dut = self.dut
        outs = self._outs()
        while True:
            await RisingEdge(dut.clk)
            rst = val(dut.resetn)
            v = val(dut.pcpi_valid)
            wt, ry, wr = outs
            self._edge(rst, v, wt, ry, wr)
            await FallingEdge(dut.clk)
            outs = self._outs()


# --------------------------------------------------------------------------
# Host driver with the hold-through-ready handshake
# --------------------------------------------------------------------------
class HoldMaster:
    def __init__(self, dut, r):
        self.dut = dut
        self.r = r
        self.completed = 0
        self.dut.pcpi_valid.value = 0

    def idle(self):
        self.dut.pcpi_valid.value = 0

    async def gap(self, n):
        """pcpi_valid=0 at exactly n rising edges (called at a falling edge)."""
        self.idle()
        await next_cycle(self.dut, n)

    def _check_wait(self, chk, op, trace, ridx):
        ready_edge = ridx + 1
        ready_hits = [i for i, t in enumerate(trace) if t[1] == 1]
        assert ready_hits == [ridx], f"CHK-008: one pcpi_ready per {op} got edges {ready_hits}"
        if ready_edge > 2:
            widx = next((i for i, t in enumerate(trace) if t[0] == 1), None)
            assert widx is not None, (f"CHK-008: pcpi_wait=1 before pcpi_ready for {op} "
                                      f"(ready at cycle {ready_edge}) got never")
            wait_edge = widx + 1
            assert wait_edge <= WAIT_DEADLINE, (
                f"CHK-008: pcpi_wait=1 no later than cycle {WAIT_DEADLINE} for {op} "
                f"got first at cycle {wait_edge}")
            assert wait_edge <= ready_edge, (
                f"CHK-008: pcpi_wait edge <= pcpi_ready edge got wait {wait_edge} "
                f"ready {ready_edge}")
            for i in range(widx, ridx):
                assert trace[i][0] == 1, (
                    f"CHK-008: pcpi_wait stays 1 from cycle {wait_edge} until pcpi_ready "
                    f"(cycle {ready_edge}) for {op} got 0 at cycle {i + 1}")

    async def execute(self, op, a, b, chk, rd=None, rs1f=None, rs2f=None, check_wait=True):
        """Issue one multiply with hold-through-ready; return pcpi_rd.
        Called at a falling edge; returns at a falling edge with pcpi_valid just dropped."""
        dut = self.dut
        insn = base.mul_insn(op, self.r, rd, rs1f, rs2f)
        dut.pcpi_insn.value = insn & MASK32
        dut.pcpi_rs1.value = a & MASK32
        dut.pcpi_rs2.value = b & MASK32
        dut.pcpi_valid.value = 1
        trace = []
        for i in range(TIMEOUT):
            await next_cycle(dut)
            wt = val(dut.pcpi_wait)
            ry = val(dut.pcpi_ready)
            wr = val(dut.pcpi_wr)
            trace.append((wt, ry, wr))
            if ry == 1:
                rd_val = val(dut.pcpi_rd)
                assert wr == 1, (f"{chk}: pcpi_wr=1 together with pcpi_ready=1 for {op} "
                                 f"got pcpi_wr={wr}")
                # Hold all inputs through the rising edge where ready is present
                await next_cycle(dut)
                dut.pcpi_valid.value = 0
                self.completed += 1
                if check_wait:
                    self._check_wait(chk, op, trace, i)
                return rd_val
            assert wr == 0, f"{chk}: pcpi_wr=0 while pcpi_ready=0 for {op} got pcpi_wr={wr} at cycle {i + 1}"
        dut.pcpi_valid.value = 0
        assert False, (f"{chk}: pcpi_ready=1 within {TIMEOUT} cycles for {op} "
                       f"rs1={a:#010x} rs2={b:#010x} got timeout")

    async def run(self, sb, chk, op, a, b, **kw):
        got = await self.execute(op, a, b, chk, **kw)
        sb.check(chk, op, a, b, got)
        self.dut._log.info(f"{chk}: {op} {a:#010x} * {b:#010x} -> {got:#010x} ok")
        return got

    async def present_non_mul(self, insn, rs1, rs2, cycles, chk="CHK-009"):
        dut = self.dut
        dut.pcpi_insn.value = insn & MASK32
        dut.pcpi_rs1.value = rs1 & MASK32
        dut.pcpi_rs2.value = rs2 & MASK32
        dut.pcpi_valid.value = 1
        for i in range(cycles):
            await next_cycle(dut)
            t = (val(dut.pcpi_wait), val(dut.pcpi_ready), val(dut.pcpi_wr))
            assert t == (0, 0, 0), (
                f"{chk}: pcpi_wait/ready/wr = 0/0/0 for non-multiply insn {insn:#010x} "
                f"at cycle {i + 1} got {t[0]}/{t[1]}/{t[2]}")
        self.idle()


async def setup(dut, salt):
    base.self_check_ref_model()
    start_clock(dut)
    for k, v in base.IDLE.items():
        getattr(dut, k).value = v
    await reset_dut(dut, cycles=5, idle=base.IDLE)
    mon = EdgeMonitor(dut)
    cocotb.start_soon(mon.run())
    r = rng(salt)
    drv = HoldMaster(dut, r)
    dut._log.info(f"PARAMS={PARAMS}")
    return drv, mon, base.Scoreboard(), r


async def finish(dut, drv, mon, chk):
    drv.idle()
    await next_cycle(dut, 10)
    assert not mon.errors, f"{chk}: CHK-001/CHK-002 monitor clean got {mon.errors}"
    assert mon.ready_count == drv.completed, (
        f"CHK-008: exactly one pcpi_ready per issued multiply ({drv.completed}) "
        f"got {mon.ready_count} ready pulses")


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------
@cocotb.test()
async def test_cov_101_mul_hold_ready(dut):
    """COV-101: CHK-003, CHK-008, CHK-002, CHK-001 - MUL with hold-through-ready handshake."""
    chk = "CHK-003"
    drv, mon, sb, r = await setup(dut, "cov101")
    ops = [(0xFFFFFFFF, 0xFFFFFFFF, 2), (0x00000000, 0x12345678, 1),
           (0x80000000, 0xFFFFFFFF, 1)]
    results = []
    for a, b, g in ops:
        got = await drv.run(sb, chk, "MUL", a, b)
        assert got == expect("MUL", a, b), (
            f"{chk}: MUL {a:#010x}*{b:#010x} expected {expect('MUL', a, b):#010x} got {got:#010x}")
        results.append(got)
        await drv.gap(g)
    assert results[0] == 0x00000001, f"{chk}: 0xFFFFFFFF*0xFFFFFFFF expected 0x00000001 got {results[0]:#010x}"
    assert results[1] == 0x00000000, f"{chk}: 0*0x12345678 expected 0x00000000 got {results[1]:#010x}"
    assert results[2] == 0x80000000, f"{chk}: 0x80000000*0xFFFFFFFF expected 0x80000000 got {results[2]:#010x}"
    assert drv.completed == 3, f"CHK-008: 3 completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_102_mulh_corners(dut):
    """COV-102: CHK-004, CHK-008, CHK-002 - MULH signed x signed corner operands."""
    chk = "CHK-004"
    drv, mon, sb, r = await setup(dut, "cov102")
    pairs = [(0x80000000, 0x80000000, 0x40000000), (0x80000000, 0x00000001, 0xFFFFFFFF),
             (0x00000005, 0xFFFFFFFB, expect("MULH", 0x00000005, 0xFFFFFFFB)),
             (0xFFFFFFFF, 0xFFFFFFFF, 0x00000000)]
    for a, b, exp in pairs:
        got = await drv.run(sb, chk, "MULH", a, b)
        assert got == exp, f"{chk}: MULH {a:#010x}*{b:#010x} expected {exp:#010x} got {got:#010x}"
        await drv.gap(1)
    assert drv.completed == len(pairs), f"CHK-008: {len(pairs)} completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_103_mulhsu_corners(dut):
    """COV-103: CHK-006, CHK-008, CHK-002 - MULHSU signed x unsigned corner operands."""
    chk = "CHK-006"
    drv, mon, sb, r = await setup(dut, "cov103")
    pairs = [(0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF), (0x80000000, 0xFFFFFFFF, 0x80000000),
             (0x00000001, 0xFFFFFFFF, 0x00000000)]
    for a, b, exp in pairs:
        got = await drv.run(sb, chk, "MULHSU", a, b)
        assert got == exp, f"{chk}: MULHSU {a:#010x}*{b:#010x} expected {exp:#010x} got {got:#010x}"
        await drv.gap(1)
    assert drv.completed == len(pairs), f"CHK-008: {len(pairs)} completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_104_mulhu_corners(dut):
    """COV-104: CHK-005, CHK-008, CHK-002 - MULHU all-ones and small operands."""
    chk = "CHK-005"
    drv, mon, sb, r = await setup(dut, "cov104")
    got = await drv.run(sb, chk, "MULHU", 0xFFFFFFFF, 0xFFFFFFFF)
    assert got == 0xFFFFFFFE, f"{chk}: MULHU all-ones expected 0xfffffffe got {got:#010x}"
    await drv.gap(1)
    got = await drv.run(sb, chk, "MULHU", 0x00000003, 0x00000007)
    assert got == 0x00000000, f"{chk}: MULHU 3*7 expected 0x00000000 got {got:#010x}"
    assert drv.completed == 2, f"CHK-008: 2 completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_105_high_low_pairs(dut):
    """COV-105: CHK-007, CHK-003, CHK-004, CHK-005, CHK-006 - high/low pairs with 1-edge gap."""
    chk = "CHK-007"
    drv, mon, sb, r = await setup(dut, "cov105")
    seq = [("MULH", 0x12345678, 0x9ABCDEF0),
           ("MULHSU", 0xFFFFFFFF, 0x80000001),
           ("MULHU", 0xDEADBEEF, 0x00010001)]
    for hop, a, b in seq:
        hi = await drv.run(sb, chk, hop, a, b, rd=RDH, rs1f=RS1F, rs2f=RS2F)
        assert hi == expect(hop, a, b), (
            f"{chk}: {hop} {a:#010x}*{b:#010x} expected {expect(hop, a, b):#010x} got {hi:#010x}")
        # pcpi_valid=0 at exactly one rising edge between high and low part
        await drv.gap(1)
        lo = await drv.run(sb, chk, "MUL", a, b, rd=RDL, rs1f=RS1F, rs2f=RS2F)
        assert lo == expect("MUL", a, b), (
            f"{chk}: MUL after {hop} {a:#010x}*{b:#010x} expected "
            f"{expect('MUL', a, b):#010x} got {lo:#010x}")
        await drv.gap(2)
    assert drv.completed == 6, f"CHK-007: 6 completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_106_high_then_mul_new_operands(dut):
    """COV-106: CHK-007, CHK-003 - MULH then MUL on different operands, no stale result."""
    chk = "CHK-007"
    drv, mon, sb, r = await setup(dut, "cov106")
    hi = await drv.run(sb, chk, "MULH", 0x11111111, 0x22222222)
    assert hi == expect("MULH", 0x11111111, 0x22222222), f"{chk}: MULH result got {hi:#010x}"
    await drv.gap(1)
    got = await drv.run(sb, chk, "MUL", 0x33333333, 0x22222222)
    exp = expect("MUL", 0x33333333, 0x22222222)
    assert got == exp, f"{chk}: MUL new operands expected {exp:#010x} got {got:#010x}"
    stale = expect("MUL", 0x11111111, 0x22222222)
    assert got != stale or stale == exp, (
        f"{chk}: MUL result of new operands got stale value {got:#010x}")
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_107_start_after_long_idle(dut):
    """COV-107: CHK-003, CHK-008 - multiply start after >= 8 idle edges."""
    chk = "CHK-003"
    drv, mon, sb, r = await setup(dut, "cov107")
    got = await drv.run(sb, chk, "MUL", 0x00000007, 0x00000009)
    assert got == 63, f"{chk}: MUL 7*9 expected 0x0000003f got {got:#010x}"
    await drv.gap(10)
    got = await drv.run(sb, "CHK-005", "MULHU", 0xFFFF0000, 0x0000FFFF)
    exp = expect("MULHU", 0xFFFF0000, 0x0000FFFF)
    assert got == exp, f"CHK-005: MULHU expected {exp:#010x} got {got:#010x}"
    assert drv.completed == 2, f"CHK-008: 2 completions expected got {drv.completed}"
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_108_non_mul_after_mul(dut):
    """COV-108: CHK-009, CHK-003 - non-multiply raised one edge after a MUL completion."""
    chk = "CHK-009"
    drv, mon, sb, r = await setup(dut, "cov108")
    got = await drv.run(sb, "CHK-003", "MUL", 0x00001234, 0x00005678)
    assert got == expect("MUL", 0x00001234, 0x00005678), f"CHK-003: MUL got {got:#010x}"
    # exactly one rising edge with pcpi_valid=0
    await drv.gap(1)
    div = base.encode_r(base.F7_MULDIV, r.randrange(32), r.randrange(32), base.DIV_OPS["DIV"],
                        r.randrange(32), base.OPCODE_OP)
    assert not base.is_mul_type(div), f"{chk}: generator produced MUL-type word {div:#x}"
    before = mon.ready_count
    await drv.present_non_mul(div, r.getrandbits(32), r.getrandbits(32), 20, chk=chk)
    await drv.gap(2)
    assert mon.ready_count == before, (
        f"{chk}: no pcpi_ready for non-multiply DIV got {mon.ready_count - before} pulses")
    add = base.encode_r(base.F7_BASE, r.randrange(32), r.randrange(32), 0b000,
                        r.randrange(32), base.OPCODE_OP)
    await drv.present_non_mul(add, r.getrandbits(32), r.getrandbits(32), 20, chk=chk)
    await drv.gap(2)
    assert mon.ready_count == before, (
        f"{chk}: no pcpi_ready for non-multiply ADD got {mon.ready_count - before} pulses")
    a, b = r.getrandbits(32), r.getrandbits(32)
    got = await drv.run(sb, "CHK-003", "MUL", a, b)
    assert got == expect("MUL", a, b), (
        f"CHK-003: final MUL {a:#010x}*{b:#010x} expected {expect('MUL', a, b):#010x} got {got:#010x}")
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_cov_109_reset_abort_recovery(dut):
    """COV-109: CHK-001, CHK-002, CHK-003, CHK-008 - reset during in-flight MULH, then MUL."""
    chk = "CHK-003"
    drv, mon, sb, r = await setup(dut, "cov109")
    a0, b0 = 0x80000000, 0x7FFFFFFF
    insn = base.mul_insn("MULH", r)
    dut.pcpi_insn.value = insn
    dut.pcpi_rs1.value = a0
    dut.pcpi_rs2.value = b0
    dut.pcpi_valid.value = 1
    busy_samples = 0
    wait_seen = False
    early = False
    for i in range(WAIT_DEADLINE):
        await next_cycle(dut)
        wt, ry, wr = val(dut.pcpi_wait), val(dut.pcpi_ready), val(dut.pcpi_wr)
        if ry == 1:
            early = True
            rd_val = val(dut.pcpi_rd)
            assert wr == 1, f"CHK-002: pcpi_wr=1 with pcpi_ready=1 got {wr}"
            await next_cycle(dut)
            dut.pcpi_valid.value = 0
            drv.completed += 1
            sb.check("CHK-004", "MULH", a0, b0, rd_val)
            break
        assert wr == 0, f"CHK-002: pcpi_wr=0 while pcpi_ready=0 got {wr}"
        if wait_seen:
            assert wt == 1, f"CHK-001: pcpi_wait held until pcpi_ready got 0 at cycle {i + 1}"
        if wt == 1:
            wait_seen = True
            busy_samples += 1
        if i >= 7 and busy_samples >= 2:
            break
    if early:
        dut._log.warning("COV-109: MULH completed before the abort point (fast configuration); "
                         "reset-abort could not be exercised")
    else:
        assert wait_seen, (f"CHK-008: pcpi_wait=1 no later than cycle {WAIT_DEADLINE} for MULH "
                           f"got never")
        dut.resetn.value = 0
        await next_cycle(dut)
        dut.pcpi_valid.value = 0
        await next_cycle(dut, 2)
    dut.resetn.value = 1
    dut.pcpi_valid.value = 0
    count_before = mon.ready_count
    for i in range(3):
        await next_cycle(dut)
        ry, wr = val(dut.pcpi_ready), val(dut.pcpi_wr)
        assert (ry, wr) == (0, 0), (f"CHK-002: no result from aborted MULH after reset got "
                                    f"pcpi_ready={ry} pcpi_wr={wr} at idle cycle {i + 1}")
    if not early:
        assert mon.ready_count == count_before == drv.completed, (
            f"CHK-002: aborted MULH must not complete got {mon.ready_count} ready pulses")
    done_before = drv.completed
    got = await drv.run(sb, chk, "MUL", 0x0000ABCD, 0x00001234)
    exp = expect("MUL", 0x0000ABCD, 0x00001234)
    assert got == exp, f"{chk}: MUL after reset expected {exp:#010x} got {got:#010x}"
    assert drv.completed == done_before + 1, f"CHK-008: MUL completes once got {drv.completed - done_before}"
    await finish(dut, drv, mon, chk)
