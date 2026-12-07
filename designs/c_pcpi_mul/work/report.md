# Verification report — c_pcpi_mul

Generated 2026-12-07T13:22:27+00:00 by NNC Pipeline.

> **UNREVIEWED RUN.** Gates not approved by a person when this ran: G1_rules, G2_contract, G3_verif_sources. These results are exploratory and cannot be signed off.

## Summary

| Item | Result |
|---|---|
| Rules | 38 — {'FAILED': 1, 'NOT_VERIFIED_BY_SIM': 29, 'VERIFIED': 8} |
| Checks | 9 — {'FAIL': 1, 'PASS': 8} |
| Tests | {'fail': 7, 'pass': 10} |
| Integration | OK |
| Code coverage (RTL), line | 96.5 % (82/85 lines) |
| Code coverage (RTL), block | 96.0 % (24/25 statement blocks and branch arms) |
| Code coverage (RTL), expression | 100.0 % (33/33 condition terms) |
| Code coverage (RTL), toggle | 100.0 % (1290/1290 bit toggles 0->1 and 1->0); 296 points left out (constant bits), all points 81.3 % (1290/1586) |
| Code coverage (RTL), functional | 100.0 % (31/31 cover points of the specification) |
| Mutation score | 91.7 % (11 killed / 1 survived / 0 not compiled) |
| Coverage target | functional 90.0 %: **target_met** (baseline 16.1 % -> 100.0 %, work/coverage.md) |
| Clock/reset domain crossings (structural, `nnc cdc`) | clean: no crossing over 1 configuration(s), work/cdc.md |
| Triage | 8 failure(s), 8 analysed: work/triage.md |
| Agent cost | US$4.9813 in 18 calls (A1 0.1346, A10 0.5909, A11 1.0845, A12 0.2013, A2 0.1209, A3 0.0503, A4 0.2596, A5 0.0279, A6 0.2505, A7 0.3561, A9 1.9048) |

## Not verified: gaps of the specification and of the tests

Found by code, no agent: parts of the RTL the specification never names, inputs no test changed (toggle coverage of the top), and what the other configurations of the run set did not check.

- Parameter STEPS_AT_ONCE: not named in the specification and no legal values given; value(s) run: 1.
- Parameter CARRY_CHAIN: not named in the specification and no legal values given; value(s) run: 4.

## Sign-off conditions

| Condition | State |
|---|---|
| Gates G1-G3 approved | **not met** |
| Interface conformance of the DUT | met |
| Every selected check PASS (no FAIL, NOT_HIT, NOT_RUN) | **not met** — FAIL 1 |
| Every planned check selected | met |
| Every rule in a check or declared not verifiable | met |
| Mutation run | met |
| Per-requirement mutation score >= 85 % | **not met** — 1 rule(s) below: RVM-T1.1-04 |
| Coverage target functional 90.0 % | met — target_met |
| Clock/reset domain crossings: no structural violation (RR-33) | met — clean: no crossing (work/cdc.md) |

## Gates

| Gate | State | Detail |
|---|---|---|
| G1_rules | PENDING | artifacts ready for review |
| G2_contract | BLOCKED | needs G1_rules approved |
| G3_verif_sources | BLOCKED | needs G2_contract approved |
| G4_signoff | BLOCKED | needs G3_verif_sources approved |

## Checks

| Check | Kind | Title | Status | Evidence |
|---|---|---|---|---|
| CHK-001 | assertion | pcpi_wait held until pcpi_ready | **FAIL** | hits 404548, fails 4828 |
| CHK-002 | assertion | Multiply completion always writes a result | **PASS** | hits 7137, fails 0 |
| CHK-003 | test | MUL lower-XLEN product | **PASS** | test_chk_003_mul_low, test_regression_random, test_cov_107_start_after_long_idle, test_cov_109_reset_abort_recovery; stopped early by another check (not counted): test_cov_101_mul_hold_ready (CHK-001), test_cov_105_high_low_pairs (CHK-001), test_cov_106_high_then_mul_new_operands (CHK-001), test_cov_108_non_mul_after_mul (CHK-001) |
| CHK-004 | test | MULH signed x signed upper half | **PASS** | test_chk_004_mulh_signed; stopped early by another check (not counted): test_cov_102_mulh_corners (CHK-001), test_cov_105_high_low_pairs (CHK-001) |
| CHK-005 | test | MULHU unsigned x unsigned upper half | **PASS** | test_chk_005_mulhu_unsigned; stopped early by another check (not counted): test_cov_104_mulhu_corners (CHK-001), test_cov_105_high_low_pairs (CHK-001) |
| CHK-006 | test | MULHSU signed x unsigned upper half | **PASS** | test_chk_006_mulhsu_mixed; stopped early by another check (not counted): test_cov_103_mulhsu_corners (CHK-001), test_cov_105_high_low_pairs (CHK-001) |
| CHK-007 | test | Back-to-back MULH[SU|U] then MUL on same operands | **PASS** | test_chk_007_high_low_sequence; stopped early by another check (not counted): test_cov_105_high_low_pairs (CHK-001), test_cov_106_high_then_mul_new_operands (CHK-001) |
| CHK-008 | test | pcpi_wait handshake for multi-cycle multiply | **PASS** | test_chk_008_wait_handshake, test_cov_107_start_after_long_idle, test_cov_109_reset_abort_recovery; stopped early by another check (not counted): test_cov_101_mul_hold_ready (CHK-001), test_cov_102_mulh_corners (CHK-001), test_cov_103_mulhsu_corners (CHK-001), test_cov_104_mulhu_corners (CHK-001) |
| CHK-009 | test | Non-multiply instructions are not acknowledged | **PASS** | test_chk_009_non_mul_ignored, test_regression_random; stopped early by another check (not counted): test_cov_108_non_mul_after_mul (CHK-001) |

## Requirement traceability (RTM)

| Rule | Spec ref | Statement | Checks | Mutation | Status |
|---|---|---|---|---|---|
| PM-T1.1.1.2-01 |  | Setting ENABLE_MUL internally enables PCPI and instantiates the picorv32_pcpi_mul core implementing the MUL[H[SU\|U]] instructions. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1.1.2-02 |  | The external PCPI interface must not be functional unless ENABLE_PCPI is also set, even when ENABLE_MUL or ENABLE_FAST_MUL internally enables PCPI. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1.1.3-01 |  | Setting ENABLE_FAST_MUL internally enables PCPI and instantiates the picorv32_pcpi_fast_mul core implementing the MUL[H[SU\|U]] instructions. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1.1.3-02 |  | When both ENABLE_MUL and ENABLE_FAST_MUL are set, ENABLE_MUL is ignored and the fast multiplier core is instantiated. | not verified: static_or_structural | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1.1.3-03 |  | With ENABLE_MUL, a MUL instruction executes in 40 cycles and a MULH[SU\|U] instruction executes in 72 cycles. | not verified: not_observable_at_interface | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1-01 |  | The PicoRV32 core asserts pcpi_valid and outputs the instruction word on pcpi_insn when an unsupported instruction is encountered with PCPI activated. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1-02 |  | The PicoRV32 core decodes the rs1 and rs2 fields and outputs the values of those registers on pcpi_rs1 and pcpi_rs2 while pcpi_valid is asserted. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1-04 |  | An external PCPI core that executes the instruction asserts pcpi_ready when execution of the instruction is finished. | CHK-003:PASS, CHK-004:PASS, CHK-005:PASS, CHK-006:PASS, CHK-008:PASS, CHK-009:PASS | 100.0 % (9/9) | **VERIFIED** |
| PM-T1.1-05 |  | A PCPI core may optionally write a result value to pcpi_rd and assert pcpi_wr when completing the instruction. | CHK-002:PASS, CHK-003:PASS, CHK-004:PASS, CHK-005:PASS, CHK-006:PASS | 100.0 % (2/2) | **VERIFIED** |
| PM-T1.1-06 |  | The PicoRV32 core decodes the rd field of the instruction and writes the value from pcpi_rd to that register. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1-07 |  | If no PCPI core acknowledges the instruction within 16 clock cycles of pcpi_valid, the core raises an illegal instruction exception and calls the interrupt handler. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| PM-T1.1-08 |  | A PCPI core needing more than a couple of cycles should assert pcpi_wait as soon as the instruction has been decoded successfully. | CHK-008:PASS, CHK-009:PASS | 100.0 % (5/5) | **VERIFIED** |
| PM-T1.1-09 |  | A PCPI core that asserted pcpi_wait should keep pcpi_wait asserted until it asserts pcpi_ready. | CHK-001:FAIL, CHK-008:PASS | 100.0 % (1/1) | **FAILED** |
| PM-T1.1-10 |  | The PicoRV32 core must not raise an illegal instruction exception for an instruction while pcpi_wait is asserted by a PCPI core. | not verified: covered_by_other_check | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-01 |  | mul multiplies XLEN-bit rs1 by XLEN-bit rs2 and writes the lower XLEN bits of the product to the destination register. | CHK-002:PASS, CHK-003:PASS, CHK-007:PASS | 87.5 % (7/8) | **VERIFIED** |
| RVM-T1.1-02 |  | mulh writes the upper XLEN bits of the full 2×XLEN-bit signed×signed product of rs1 and rs2 to the destination register. | CHK-002:PASS, CHK-004:PASS, CHK-007:PASS | 88.9 % (8/9) | **VERIFIED** |
| RVM-T1.1-03 |  | mulhu writes the upper XLEN bits of the full 2×XLEN-bit unsigned×unsigned product of rs1 and rs2 to the destination register. | CHK-002:PASS, CHK-005:PASS, CHK-007:PASS | 88.9 % (8/9) | **VERIFIED** |
| RVM-T1.1-04 |  | mulhsu writes the upper XLEN bits of the full 2×XLEN-bit product of signed rs1 by unsigned rs2 to the destination register. | CHK-002:PASS, CHK-006:PASS, CHK-007:PASS | 80.0 % (4/5) **below** | **VERIFIED** |
| RVM-T1.1-05 |  | Software should use the sequence mulh rdh,rs1,rs2 followed by mul rdl,rs1,rs2. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-06 |  | mulhu or mulhsu may be used instead of mulh in the recommended high/low multiply sequence when appropriate. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-07 |  | The source register specifiers rs1 and rs2 must appear in the same order in both instructions of the high/low multiply sequence. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-08 |  | In the high/low multiply sequence, rdh must not be the same register as rs1 or rs2. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-09 |  | Microarchitectures may fuse the mulh/mul sequence into a single multiply operation instead of performing two separate multiplies. | CHK-007:PASS | — | **VERIFIED** |
| RVM-T1.1-10 |  | mulw multiplies the lower 32 bits of the source registers and writes the sign extension of the lower 32 bits of the result to the destination register. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.1-11 |  | Signed arguments must be proper 32-bit signed values and unsigned arguments must have their upper 32 bits clear. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-01 |  | div and divu perform XLEN-bit signed and unsigned integer division of rs1 by rs2 respectively, rounding towards zero. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-02 |  | rem and remu return the remainder of the corresponding signed and unsigned division of rs1 by rs2. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-03 |  | The sign of a nonzero rem result equals the sign of the dividend. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-04 |  | Results satisfy dividend = divisor × quotient + remainder. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-05 |  | Software should use div rdq,rs1,rs2 followed by rem rdr,rs1,rs2; divu and remu may be used if appropriate. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-06 |  | In the quotient/remainder sequence, rdq must not be the same register as rs1 or rs2. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-07 |  | Microarchitectures may fuse the div/rem sequence into a single divide operation instead of performing two separate divides. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-08 |  | divw and divuw divide the lower 32 bits of rs1 by the lower 32 bits of rs2 (signed/unsigned), placing the 32-bit quotient sign-extended to 64 bits in rd. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-09 |  | remw and remuw return the signed and unsigned 32-bit remainder, always sign-extended to 64 bits, including on a divide by zero. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-10 |  | Division by zero returns a quotient with all bits set (2^L-1 for divu/divuw, −1 for div/divw) and a remainder equal to the dividend. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVM-T1.2-11 |  | Signed division overflow returns a quotient equal to the dividend -2^(L-1) for div/divw and a remainder of zero for rem/remw. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RVL-T1-01 |  | Custom instruction-set extensions should avoid using major opcodes marked _reserved_, as these might be used by future standard extensions. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |
| RVL-T1-03 |  | Custom instruction-set extensions within the base 32-bit instruction format should use the major opcodes _custom-0_ through _custom-3_. | not verified: design_guideline | — | **NOT_VERIFIED_BY_SIM** |

## Mutants

| ID | File:line | Operator | Status | Caught by | Rules | Equivalent? |
|---|---|---|---|---|---|---|
| M01 | picorv32.v:2275 | negate_if | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04 |  |
| M02 | picorv32.v:2227 | eq_to_ne | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-08, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03 |  |
| M03 | picorv32.v:2227 | and_to_or | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-08, PM-T1.1-09 |  |
| M04 | picorv32.v:2300 | negate_if | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04, PM-T1.1-04 |  |
| M05 | picorv32.v:2257 | eq_to_ne | survived |  | RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04 | claimed: With the default CARRY_CHAIN=4, the mutant uses the full carry-save branch instead of the 4-bit carry-chain branch. Both branches keep rd+rdx equal to the same  |
| M06 | picorv32.v:2227 | and_to_or | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-08, RVM-T1.1-01 |  |
| M07 | picorv32.v:2284 | negate_if | killed | test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_high_low_sequence, test_c | RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04 |  |
| M08 | picorv32.v:2227 | eq_to_ne | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-08, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03 |  |
| M09 | picorv32.v:2227 | and_to_or | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-08 |  |
| M10 | picorv32.v:2310 | negate_if | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-05, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03 |  |
| M11 | picorv32.v:2310 | and_to_or | killed | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_hig | PM-T1.1-04, PM-T1.1-05, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03 |  |
| M12 | picorv32.v:2279 | negate_if | killed | test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_high_low_sequence, test_c | RVM-T1.1-02, RVM-T1.1-04, RVM-T1.1-03 |  |

## Not verified by this run

- Formal proof (`nnc config <ip> formal=on`) was not run.
- Domain crossings were checked structurally (synchronizer structure, `nnc cdc`); gray coding and handshake protocols are not proven by that check.
- Sign-off STA, place and route and DFT are outside this flow (docs/SIGNOFF_SCOPE.md); `nnc rtl-check` gives a synthesis estimate of area and the longest combinational path.
- Rules marked NOT_VERIFIED_BY_SIM carry the contract's reason (static, structural, not observable...).
- Only the default parameter configuration was simulated (no run_set.json).
