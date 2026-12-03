"""cocotb testbench for picorv32_pcpi_mul (PCPI multiply co-processor).

Checks covered: CHK-003..CHK-009 (directed tests) and CHK-001/CHK-002 (SVA,
exercised by all tests and especially by test_regression_random).

Timing model: inputs are driven just after a falling edge, outputs are sampled
at the falling edge. A value sampled at the falling edge after rising edge i is
the value the DUT produced at edge i; the next rising edge (i+1) samples it.
"""

import cocotb
from cocotb.triggers import FallingEdge

from nnc_cocotb import *

MASK32 = 0xFFFFFFFF
OPCODE_OP = 0b0110011
OPCODE_OP_IMM = 0b0010011
OPCODE_CUSTOM0 = 0b0001011
F7_MULDIV = 0b0000001
F7_BASE = 0b0000000
F7_ALT = 0b0100000

# Standard RV32M funct3 encodings (plan assumption)
MUL_OPS = {"MUL": 0b000, "MULH": 0b001, "MULHSU": 0b010, "MULHU": 0b011}
HIGH_OPS = ["MULH", "MULHSU", "MULHU"]
DIV_OPS = {"DIV": 0b100, "DIVU": 0b101, "REM": 0b110, "REMU": 0b111}

CORNERS = [0x00000000, 0x00000001, 0xFFFFFFFF, 0x80000000,
           0x7FFFFFFF, 0x00010000, 0xAAAAAAAA]
CORNER_PAIRS = [(a, b) for a in CORNERS for b in CORNERS]

TIMEOUT = 1000          # completion timeout per multiply (plan assumption)
N_RANDOM = 1000         # random pairs per operation
WAIT_DEADLINE = 16      # pcpi_wait must be seen no later than this edge

IDLE = {"pcpi_valid": 0, "pcpi_insn": 0, "pcpi_rs1": 0, "pcpi_rs2": 0}


# --------------------------------------------------------------------------
# Encoding helpers and reference model (from the RISC-V M spec text only)
# --------------------------------------------------------------------------
def encode_r(funct7, rs2, rs1, funct3, rd, opcode):
    return (((funct7 & 0x7F) << 25) | ((rs2 & 0x1F) << 20) | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12) | ((rd & 0x1F) << 7) | (opcode & 0x7F))


def mul_insn(op, r, rd=None, rs1f=None, rs2f=None):
    rd = r.randrange(32) if rd is None else rd
    rs1f = r.randrange(32) if rs1f is None else rs1f
    rs2f = r.randrange(32) if rs2f is None else rs2f
    return encode_r(F7_MULDIV, rs2f, rs1f, MUL_OPS[op], rd, OPCODE_OP)


def is_mul_type(word):
    return (word & 0x7F) == OPCODE_OP and ((word >> 25) & 0x7F) == F7_MULDIV \
        and ((word >> 12) & 0x7) in MUL_OPS.values()


def to_signed(x):
    x &= MASK32
    return x - (1 << 32) if x & 0x80000000 else x


def ref_model(op, a, b):
    """Expected pcpi_rd for a multiply op with rs1=a, rs2=b."""
    a &= MASK32
    b &= MASK32
    if op == "MUL":
        return (a * b) & MASK32
    if op == "MULH":
        p = to_signed(a) * to_signed(b)
    elif op == "MULHU":
        p = a * b
    elif op == "MULHSU":
        p = to_signed(a) * b
    else:
        raise ValueError(op)
    # bits [63:32] of the 2*XLEN two's-complement product
    return (p >> 32) & MASK32


def self_check_ref_model():
    """Spec examples, guards the reference model itself."""
    ex = [("MUL", 0xFFFFFFFF, 0xFFFFFFFF, 0x00000001),
          ("MUL", 0x80000000, 0xFFFFFFFF, 0x80000000),
          ("MULH", 0xFFFFFFFF, 0xFFFFFFFF, 0x00000000),
          ("MULH", 0x80000000, 0x80000000, 0x40000000),
          ("MULH", 0x80000000, 0x00000001, 0xFFFFFFFF),
          ("MULHU", 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFE),
          ("MULHU", 0x80000000, 0x80000000, 0x40000000),
          ("MULHSU", 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF),
          ("MULHSU", 0x00000001, 0xFFFFFFFF, 0x00000000),
          ("MULHSU", 0x80000000, 0xFFFFFFFF, 0x80000000)]
    for op, a, b, exp in ex:
        got = ref_model(op, a, b)
        assert got == exp, f"reference model: {op} {a:#x}*{b:#x} expected {exp:#x} got {got:#x}"


def rand_operand(r):
    k = r.random()
    if k < 0.15:
        return r.choice(CORNERS)
    if k < 0.25:
        return r.randrange(0, 256)
    if k < 0.35:
        return (MASK32 - r.randrange(0, 256)) & MASK32
    if k < 0.42:
        return (1 << r.randrange(32)) & MASK32
    return r.getrandbits(32)


def rand_non_mul_word(r):
    for _ in range(1000):
        w = r.getrandbits(32)
        if not ((w & 0x7F) == OPCODE_OP and ((w >> 25) & 0x7F) == F7_MULDIV):
            return w
    return 0x00000013  # NOP (addi x0,x0,0), not a MUL-type encoding


def rand_reg_excluding(r, excl):
    choices = [x for x in range(32) if x not in excl]
    return r.choice(choices)


# --------------------------------------------------------------------------
# Protocol models
# --------------------------------------------------------------------------
class PcpiMaster:
    """PCPI requester (PicoRV32 role). Holds valid/insn/rs1/rs2 stable until
    pcpi_ready=1 is sampled, then drops pcpi_valid."""

    def __init__(self, dut, timeout=TIMEOUT):
        self.dut = dut
        self.timeout = timeout
        self.completed = 0
        self.idle()

    def idle(self):
        self.dut.pcpi_valid.value = 0

    async def gap(self, n):
        """Keep pcpi_valid=0 for n cycles (n>=1)."""
        self.idle()
        await next_cycle(self.dut, n)

    async def execute(self, insn, rs1, rs2, chk="CHK-003"):
        """Issue one multiply; return dict with rd and per-edge trace.
        trace[i] = (wait, ready, wr) produced at rising edge i (edge 0 is the
        first edge at which pcpi_valid=1 is sampled)."""
        dut = self.dut
        dut.pcpi_insn.value = insn & MASK32
        dut.pcpi_rs1.value = rs1 & MASK32
        dut.pcpi_rs2.value = rs2 & MASK32
        dut.pcpi_valid.value = 1
        trace = []
        for i in range(self.timeout):
            await next_cycle(dut)
            wt = val(dut.pcpi_wait)
            rd_y = val(dut.pcpi_ready)
            wr = val(dut.pcpi_wr)
            trace.append((wt, rd_y, wr))
            if rd_y == 1:
                rd = val(dut.pcpi_rd)
                assert wr == 1, f"{chk}: pcpi_wr=1 together with pcpi_ready=1 got pcpi_wr={wr}"
                self.idle()
                self.completed += 1
                return {"rd": rd, "trace": trace, "ready_idx": i}
            assert wr == 0, f"{chk}: pcpi_wr=0 while pcpi_ready=0 got pcpi_wr={wr} at edge {i}"
        self.idle()
        assert False, (f"{chk}: pcpi_ready=1 within {self.timeout} cycles for insn "
                       f"{insn:#010x} rs1={rs1:#010x} rs2={rs2:#010x} got timeout")

    async def present_non_mul(self, insn, rs1, rs2, cycles, chk="CHK-009"):
        """Hold a non-multiply instruction for 'cycles' edges; outputs must stay 0."""
        dut = self.dut
        dut.pcpi_insn.value = insn & MASK32
        dut.pcpi_rs1.value = rs1 & MASK32
        dut.pcpi_rs2.value = rs2 & MASK32
        dut.pcpi_valid.value = 1
        for i in range(cycles):
            await next_cycle(dut)
            wt = val(dut.pcpi_wait)
            rd_y = val(dut.pcpi_ready)
            wr = val(dut.pcpi_wr)
            assert (wt, rd_y, wr) == (0, 0, 0), (
                f"{chk}: pcpi_wait/ready/wr = 0/0/0 for non-multiply insn {insn:#010x} "
                f"at edge {i} got {wt}/{rd_y}/{wr}")
        self.idle()


class PcpiMonitor:
    """Counts pcpi_ready pulses and checks ready<->wr pairing (CHK-002 mirror)."""

    def __init__(self, dut):
        self.dut = dut
        self.ready_count = 0
        self.errors = []

    async def run(self):
        dut = self.dut
        while True:
            await FallingEdge(dut.clk)
            if val(dut.resetn) != 1:
                continue
            r = val(dut.pcpi_ready)
            w = val(dut.pcpi_wr)
            if r == 1:
                self.ready_count += 1
            if r != w and len(self.errors) < 10:
                self.errors.append(f"pcpi_ready={r} pcpi_wr={w}")


class Scoreboard:
    def __init__(self):
        self.count = 0

    def check(self, chk, op, a, b, got):
        exp = ref_model(op, a, b)
        assert got == exp, (f"{chk}: {op} rs1={a:#010x} rs2={b:#010x} expected pcpi_rd="
                            f"{exp:#010x} got {got if got is None else hex(got)}")
        self.count += 1


async def setup(dut, salt):
    self_check_ref_model()
    start_clock(dut)
    for k, v in IDLE.items():
        getattr(dut, k).value = v
    await reset_dut(dut, cycles=5, idle=IDLE)
    mon = PcpiMonitor(dut)
    cocotb.start_soon(mon.run())
    drv = PcpiMaster(dut)
    dut._log.info(f"PARAMS={PARAMS}")
    return drv, mon, Scoreboard(), rng(salt)


async def finish(dut, drv, mon, chk):
    drv.idle()
    await next_cycle(dut, 20)
    assert not mon.errors, f"CHK-002: pcpi_ready==pcpi_wr at every edge got {mon.errors}"
    assert mon.ready_count == drv.completed, (
        f"{chk}: exactly one pcpi_ready per issued multiply ({drv.completed}) "
        f"got {mon.ready_count} ready pulses")


async def run_op_suite(dut, op, chk, salt):
    drv, mon, sb, r = await setup(dut, salt)
    pairs = list(CORNER_PAIRS) + [(rand_operand(r), rand_operand(r)) for _ in range(N_RANDOM)]
    for a, b in pairs:
        res = await drv.execute(mul_insn(op, r), a, b, chk=chk)
        sb.check(chk, op, a, b, res["rd"])
        await drv.gap(1 + (r.random() < 0.2) * r.randrange(1, 3))
    await finish(dut, drv, mon, chk)
    dut._log.info(f"{chk}: {sb.count} {op} operations checked")


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------
@cocotb.test()
async def test_chk_003_mul_low(dut):
    """CHK-003: MUL returns lower 32 bits of rs1*rs2 with pcpi_ready=pcpi_wr=1."""
    await run_op_suite(dut, "MUL", "CHK-003", "chk003")


@cocotb.test()
async def test_chk_004_mulh_signed(dut):
    """CHK-004: MULH returns bits[63:32] of signed x signed product."""
    await run_op_suite(dut, "MULH", "CHK-004", "chk004")


@cocotb.test()
async def test_chk_005_mulhu_unsigned(dut):
    """CHK-005: MULHU returns bits[63:32] of unsigned x unsigned product."""
    await run_op_suite(dut, "MULHU", "CHK-005", "chk005")


@cocotb.test()
async def test_chk_006_mulhsu_mixed(dut):
    """CHK-006: MULHSU returns bits[63:32] of signed rs1 x unsigned rs2."""
    await run_op_suite(dut, "MULHSU", "CHK-006", "chk006")


@cocotb.test()
async def test_chk_007_high_low_sequence(dut):
    """CHK-007: MULH[S|U] then MUL on same operands; fused or not, both correct."""
    chk = "CHK-007"
    drv, mon, sb, r = await setup(dut, "chk007")

    async def pair_seq(a, b, gap_cycles):
        rs1f = r.randrange(32)
        rs2f = r.randrange(32)
        rdh = rand_reg_excluding(r, {rs1f, rs2f})
        rdl = rand_reg_excluding(r, {rdh})
        hop = r.choice(HIGH_OPS)
        res = await drv.execute(mul_insn(hop, r, rdh, rs1f, rs2f), a, b, chk=chk)
        sb.check(chk, hop, a, b, res["rd"])
        await drv.gap(gap_cycles)
        res = await drv.execute(mul_insn("MUL", r, rdl, rs1f, rs2f), a, b, chk=chk)
        sb.check(chk, "MUL", a, b, res["rd"])
        await drv.gap(1 + r.randrange(0, 3))

    # Phase 1: exactly 1 cycle of pcpi_valid=0 between high and low parts
    pairs = list(CORNER_PAIRS) + [(rand_operand(r), rand_operand(r)) for _ in range(200)]
    for a, b in pairs:
        await pair_seq(a, b, 1)

    # Phase 2: 0..3 extra idle cycles on top of the mandatory 1-cycle valid=0 gap
    for _ in range(120):
        await pair_seq(rand_operand(r), rand_operand(r), 1 + r.randrange(0, 4))

    # Phase 3: interleaved operations on different operands (no stale/mixed result)
    for _ in range(100):
        a, b = rand_operand(r), rand_operand(r)
        c, d = rand_operand(r), rand_operand(r)
        seq = [(r.choice(HIGH_OPS), a, b), (r.choice(list(MUL_OPS)), c, d),
               ("MUL", a, b), (r.choice(HIGH_OPS), c, d), ("MUL", c, d)]
        for op, x, y in seq:
            res = await drv.execute(mul_insn(op, r), x, y, chk=chk)
            sb.check(chk, op, x, y, res["rd"])
            await drv.gap(1 + r.randrange(0, 4))

    await finish(dut, drv, mon, chk)
    dut._log.info(f"{chk}: {sb.count} operations checked")


@cocotb.test()
async def test_chk_008_wait_handshake(dut):
    """CHK-008: pcpi_wait asserted by cycle 16 and held until pcpi_ready (also CHK-001)."""
    chk = "CHK-008"
    drv, mon, sb, r = await setup(dut, "chk008")
    for op in MUL_OPS:
        for _ in range(10):
            a, b = rand_operand(r), rand_operand(r)
            res = await drv.execute(mul_insn(op, r), a, b, chk=chk)
            sb.check(chk, op, a, b, res["rd"])
            trace = res["trace"]
            ridx = res["ready_idx"]
            # value produced at edge i is sampled at edge i+1
            ready_edge = ridx + 1
            ready_hits = [i for i, t in enumerate(trace) if t[1] == 1]
            assert ready_hits == [ridx], f"{chk}: one pcpi_ready per {op} got edges {ready_hits}"
            if ready_edge > 2:
                widx = next((i for i, t in enumerate(trace) if t[0] == 1), None)
                assert widx is not None, (f"{chk}: pcpi_wait=1 before pcpi_ready for {op} "
                                          f"(ready at edge {ready_edge}) got never")
                wait_edge = widx + 1
                assert wait_edge <= WAIT_DEADLINE, (
                    f"{chk}: pcpi_wait=1 no later than cycle {WAIT_DEADLINE} for {op} "
                    f"got first at cycle {wait_edge}")
                assert wait_edge <= ready_edge, (
                    f"{chk}: pcpi_wait edge <= pcpi_ready edge got wait {wait_edge} ready {ready_edge}")
                for i in range(widx, ridx):
                    assert trace[i][0] == 1, (
                        f"{chk}: pcpi_wait stays 1 from cycle {wait_edge} until pcpi_ready "
                        f"(cycle {ready_edge}) for {op} got 0 at cycle {i + 1}")
            await drv.gap(1 + r.randrange(0, 3))
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_chk_009_non_mul_ignored(dut):
    """CHK-009: non-multiply instructions leave pcpi_wait/ready/wr low."""
    chk = "CHK-009"
    drv, mon, sb, r = await setup(dut, "chk009")
    items = []
    for name, f3 in DIV_OPS.items():
        items.append((name, encode_r(F7_MULDIV, r.randrange(32), r.randrange(32), f3,
                                     r.randrange(32), OPCODE_OP)))
    items.append(("ADD", encode_r(F7_BASE, r.randrange(32), r.randrange(32), 0b000,
                                  r.randrange(32), OPCODE_OP)))
    for f3 in range(8):
        items.append((f"OP f7=0100000 f3={f3}", encode_r(F7_ALT, r.randrange(32), r.randrange(32),
                                                          f3, r.randrange(32), OPCODE_OP)))
    items.append(("f7=1 f3=0 OP-IMM", encode_r(F7_MULDIV, r.randrange(32), r.randrange(32), 0b000,
                                               r.randrange(32), OPCODE_OP_IMM)))
    items.append(("f7=1 f3=0 custom-0", encode_r(F7_MULDIV, r.randrange(32), r.randrange(32), 0b000,
                                                 r.randrange(32), OPCODE_CUSTOM0)))
    for i in range(30):
        items.append((f"random#{i}", rand_non_mul_word(r)))

    for name, insn in items:
        assert not is_mul_type(insn), f"{chk}: test generator produced MUL-type word {insn:#x}"
        dut._log.debug(f"{chk}: presenting {name} {insn:#010x}")
        await drv.present_non_mul(insn, r.getrandbits(32), r.getrandbits(32), 20, chk=chk)
        await drv.gap(2)

    assert mon.ready_count == 0, f"{chk}: no pcpi_ready for non-multiply insns got {mon.ready_count}"
    # Final legal MUL
    a, b = rand_operand(r), rand_operand(r)
    res = await drv.execute(mul_insn("MUL", r), a, b, chk=chk)
    sb.check(chk, "MUL", a, b, res["rd"])
    await finish(dut, drv, mon, chk)


@cocotb.test()
async def test_regression_random(dut):
    """CHK-001, CHK-002, CHK-003..CHK-009: broad random legal PCPI traffic with scoreboard."""
    chk = "REGRESSION"
    drv, mon, sb, r = await setup(dut, "regression")
    ops = list(MUL_OPS)
    n_non_mul = 0
    for _ in range(1500):
        k = r.random()
        if k < 0.1:
            # Non-multiply instruction presented until the host's timeout (1..20 cycles)
            insn = r.choice([
                encode_r(F7_MULDIV, r.randrange(32), r.randrange(32), r.choice(list(DIV_OPS.values())),
                         r.randrange(32), OPCODE_OP),
                rand_non_mul_word(r)])
            await drv.present_non_mul(insn, r.getrandbits(32), r.getrandbits(32),
                                      r.randrange(1, 21), chk="CHK-009")
            n_non_mul += 1
        elif k < 0.3:
            a, b = rand_operand(r), rand_operand(r)
            hop = r.choice(HIGH_OPS)
            rs1f, rs2f = r.randrange(32), r.randrange(32)
            rdh = rand_reg_excluding(r, {rs1f, rs2f})
            res = await drv.execute(mul_insn(hop, r, rdh, rs1f, rs2f), a, b, chk="CHK-007")
            sb.check("CHK-007", hop, a, b, res["rd"])
            await drv.gap(1 + r.randrange(0, 4))
            res = await drv.execute(mul_insn("MUL", r, None, rs1f, rs2f), a, b, chk="CHK-007")
            sb.check("CHK-007", "MUL", a, b, res["rd"])
        else:
            op = r.choice(ops)
            a, b = rand_operand(r), rand_operand(r)
            res = await drv.execute(mul_insn(op, r), a, b, chk=chk)
            sb.check(chk, op, a, b, res["rd"])
        # random inter-instruction delay (host-side back pressure)
        await drv.gap(1 + (r.randrange(0, 8) if r.random() < 0.4 else 0))
    await finish(dut, drv, mon, chk)
    dut._log.info(f"{chk}: {sb.count} multiplies checked, {n_non_mul} non-multiply items")
