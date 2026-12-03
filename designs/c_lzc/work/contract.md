# Verification contract (Gate 2)

```
interface: 4 ports, 1 parameters, clock nnc_clk, reset None
checks: 5 {'assertion': 4, 'test': 1}  rules 5: in checks 4, not verified 1, uncovered 0 (after first pass 0), unknown IDs 0
calls: 1 (0 cached)  cost US$0.0681
```

> **UNREVIEWED:** built while G1_rules was not approved.

## Interface

| Port | Dir | Width | Type |
|---|---|---|---|
| nnc_clk | input | 1 | Clock (virtual) |
| in_i | input | 2 | Data |
| cnt_o | output | 1 | Data |
| empty_o | output | 1 | Data |

## Checks

| ID | Kind | Group | Title | Rules | Behavior / expected |
|---|---|---|---|---|---|
| CHK-001 | assertion | lzc | Leading-zero count for non-zero input | LZ-T1.1-02 | At every rising edge of nnc_clk: if in_i != 2'b00, then cnt_o equals the number of leading zeros of in_i counted from the MSB, in the same sample with no delay: in_i[1]=1 (2'b10 or 2'b11) gives cnt_o=0, and in_i=2'b01 gives cnt_o=1. |
| CHK-002 | assertion | lzc | empty_o asserted for all-zero input | LZ-T1.1-03 | At every rising edge of nnc_clk: if in_i == 2'b00, then empty_o == 1 in the same sample with no delay. |
| CHK-003 | assertion | lzc | cnt_o = Width-1 for all-zero input | LZ-T1.1-04 | At every rising edge of nnc_clk: if in_i == 2'b00, then cnt_o == 1 (Width-1 = 2-1) in the same sample with no delay. |
| CHK-004 | assertion | lzc | empty_o deasserted for non-zero input | LZ-T1.1-05 | At every rising edge of nnc_clk: if in_i != 2'b00, then empty_o == 0 in the same sample with no delay. |
| CHK-005 | test | lzc | Exhaustive input sweep (leading-zero mode) | LZ-T1.1-02, LZ-T1.1-03, LZ-T1.1-04, LZ-T1.1-05 | Drive every value of in_i and compare cnt_o and empty_o against a reference model of the leading-zero count. — STIMULUS: Drive in_i to 2'b00, 2'b01, 2'b10 and 2'b11 in turn. Change in_i only on the falling edge of nnc_clk and hold each value for 1 cycle. Then drive 200 cycles of uniform random in_i values the same way, including repeated values and back-to-back changes. — EXPECTED: At the rising edge after each value is applied: in_i=2'b00 gives empty_o=1 and cnt_o=1; in_i=2'b01 gives empty_o=0 and cnt_o=1; in_i=2'b10 gives empty_o=0 and cnt_o=0; in_i=2'b11 gives empty_o=0 and cnt_o=0. No cycles of latency (combinational). All 4 input values are covered at least once. |

## Not verified by simulation

| Rule | Reason | Note |
|---|---|---|
| LZ-T1.1-01 | not_applicable_to_dut | Mode is fixed to LZC_LEADING_ZERO_CNT for every run. The trailing-zero mode (LZC_TRAILING_ZERO_CNT) cannot be run in this configuration. |

## Assumptions

- cc_lzc is purely combinational: cnt_o and empty_o have settled by the next rising edge of the virtual clock nnc_clk after in_i changes. So all checks compare inputs and outputs at the same sample, with no delay.
- The Width parameter is 2 (default, not overridden), so cnt_o is 1 bit and the all-zero value of cnt_o is Width-1 = 1.
