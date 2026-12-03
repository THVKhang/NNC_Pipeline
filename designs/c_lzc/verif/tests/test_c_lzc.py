"""cocotb testbench for cc_lzc (Mode = LZC_LEADING_ZERO_CNT, fixed).

Everything below comes from the specification text:
  - leading-zero mode: cnt_o = number of leading zeros of in_i, counted from the MSB
  - empty_o is asserted when every bit of in_i is zero
  - when in_i is all zeros, cnt_o holds the maximum number of zeros - 1 (= Width-1)
  - the unit is combinational (no latency)
"""

import cocotb

from nnc_cocotb import *  # noqa: F401,F403


# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------
def _width(dut) -> int:
    w = None
    try:
        w = PARAMS.get("Width")
    except Exception:
        w = None
    if w is None:
        try:
            w = len(dut.in_i)
        except Exception:
            w = 2
    return int(w)


def _cnt_width(width: int) -> int:
    # cnt_o is wide enough to hold Width-1; at least 1 bit
    return max(1, (width - 1).bit_length())


# ---------------------------------------------------------------------------
# Reference model (leading-zero mode)
# ---------------------------------------------------------------------------
class LzcRefModel:
    def __init__(self, width: int):
        self.width = width
        self.cnt_mask = (1 << _cnt_width(width)) - 1

    def predict(self, value: int):
        """Return (cnt, empty) for an input value."""
        value &= (1 << self.width) - 1
        if value == 0:
            return (self.width - 1) & self.cnt_mask, 1
        zeros = 0
        for bit in range(self.width - 1, -1, -1):
            if (value >> bit) & 1:
                break
            zeros += 1
        return zeros & self.cnt_mask, 0


# ---------------------------------------------------------------------------
# Driver + checker
# ---------------------------------------------------------------------------
class LzcDriver:
    """Drives in_i right after a falling edge and holds it for whole cycles."""

    def __init__(self, dut):
        self.dut = dut

    async def apply(self, value: int, hold_cycles: int = 1):
        self.dut.in_i.value = value
        await next_cycle(self.dut, hold_cycles)


class LzcChecker:
    def __init__(self, dut, model: LzcRefModel, chk_id: str = "CHK-005"):
        self.dut = dut
        self.model = model
        self.chk_id = chk_id
        self.seen = set()
        self.count = 0

    def check(self, value: int):
        exp_cnt, exp_empty = self.model.predict(value)
        got_cnt = val(self.dut.cnt_o)
        got_empty = val(self.dut.empty_o)
        self.seen.add(value)
        self.count += 1
        w = self.model.width
        # main scoreboard check
        assert got_empty == exp_empty, (
            f"{self.chk_id}: in_i={value:0{w}b} expected empty_o={exp_empty} got {got_empty}"
        )
        assert got_cnt == exp_cnt, (
            f"{self.chk_id}: in_i={value:0{w}b} expected cnt_o={exp_cnt} got {got_cnt}"
        )
        # mirror of the assertion checks (CHK-001..004)
        if value == 0:
            assert got_empty == 1, f"CHK-002: in_i=0 expected empty_o=1 got {got_empty}"
            assert got_cnt == ((w - 1) & self.model.cnt_mask), (
                f"CHK-003: in_i=0 expected cnt_o={w - 1} got {got_cnt}"
            )
        else:
            assert got_empty == 0, (
                f"CHK-004: in_i={value:0{w}b} expected empty_o=0 got {got_empty}"
            )
            assert got_cnt == exp_cnt, (
                f"CHK-001: in_i={value:0{w}b} expected cnt_o={exp_cnt} got {got_cnt}"
            )


async def _setup(dut):
    start_clock(dut)
    dut.in_i.value = 0
    await next_cycle(dut, 1)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
@cocotb.test()
async def test_chk_005_exhaustive_sweep(dut):
    """CHK-005: exhaustive in_i sweep + 200 random cycles, leading-zero mode reference model.
    Also exercises CHK-001..CHK-004."""
    await _setup(dut)
    width = _width(dut)
    model = LzcRefModel(width)
    drv = LzcDriver(dut)
    chk = LzcChecker(dut, model, "CHK-005")

    # Explicit spec values for the default Width = 2
    if width == 2:
        table = {0b00: (1, 1), 0b01: (1, 0), 0b10: (0, 0), 0b11: (0, 0)}
        for v, (cnt, empty) in table.items():
            assert model.predict(v) == (cnt, empty), (
                f"CHK-005: reference model mismatch for in_i={v:02b}"
            )

    # Exhaustive sweep, one cycle per value (no latency allowed)
    for v in range(1 << width):
        await drv.apply(v, 1)
        chk.check(v)

    # 200 random cycles, including repeats and back-to-back changes
    r = rng("chk005")
    prev = None
    repeats = 0
    for i in range(200):
        if prev is not None and i % 17 == 5:
            v = prev  # force a repeated value
        else:
            v = r.randrange(1 << width)
        if v == prev:
            repeats += 1
        await drv.apply(v, 1)
        chk.check(v)
        prev = v

    all_vals = set(range(1 << width))
    assert all_vals <= chk.seen, (
        f"CHK-005: expected all {len(all_vals)} input values covered got {sorted(chk.seen)}"
    )
    assert repeats > 0, "CHK-005: expected at least one repeated value got none"
    dut._log.info(f"CHK-005: {chk.count} samples checked, {repeats} repeats")


@cocotb.test()
async def test_regression_random(dut):
    """CHK-001, CHK-002, CHK-003, CHK-004, CHK-005: broad random traffic with random hold times,
    checked against the reference model every cycle."""
    await _setup(dut)
    width = _width(dut)
    model = LzcRefModel(width)
    drv = LzcDriver(dut)
    chk = LzcChecker(dut, model, "CHK-005")
    r = rng("regression")

    for _ in range(1000):
        mode = r.random()
        if mode < 0.15:
            v = 0
        elif mode < 0.3:
            v = (1 << width) - 1
        elif mode < 0.45:
            v = 1 << r.randrange(width)  # one-hot: every leading-zero count
        else:
            v = r.randrange(1 << width)
        hold = 1 if r.random() < 0.7 else r.randint(2, 4)
        dut.in_i.value = v
        for _h in range(hold):
            await next_cycle(dut, 1)
            chk.check(v)

    all_vals = set(range(1 << width))
    if width <= 10:
        assert all_vals <= chk.seen, (
            f"CHK-005: expected all input values covered got {sorted(chk.seen)}"
        )
    dut._log.info(f"regression: {chk.count} samples checked")
