# Verification report — c_rr_arb_tree

Generated 2026-12-07T13:21:57+00:00 by NNC Pipeline.

> **UNREVIEWED RUN.** Gates not approved by a person when this ran: G1_rules, G2_contract, G3_verif_sources. These results are exploratory and cannot be signed off.

## Summary

| Item | Result |
|---|---|
| Rules | 20 — {'FAILED': 2, 'NOT_VERIFIED_BY_SIM': 9, 'VERIFIED': 9} |
| Checks | 10 — {'FAIL': 1, 'PASS': 9} |
| Tests | {'fail': 2, 'pass': 5} |
| Run set | 7 runs in 7 configurations (base, NumIn_1, NumIn_129, ExtPrio_1, AxiVldRdy_1, LockIn_1, FairArb_0); primary base.s1 |
| Integration | OK |
| Code coverage (RTL), line | 99.6 % (264/265 lines); 273 points left out (package code the design does not contain), all points 49.1 % (264/538) |
| Code coverage (RTL), block | 100.0 % (35/35 statement blocks and branch arms); 161 points left out (package code the design does not contain), all points 17.9 % (35/196) |
| Code coverage (RTL), expression | 95.5 % (5649/5918 condition terms) |
| Code coverage (RTL), toggle | 97.2 % (10643/10944 bit toggles 0->1 and 1->0); 8 points left out (constant bits), all points 97.2 % (10643/10952) |
| Code coverage (RTL), functional | 93.3 % (28/30 cover points of the specification) |
| Mutation score | 83.3 % (10 killed / 2 survived / 0 not compiled) |
| Coverage target | not requested (`nnc cover <design> --target <n> --metric <m>`) |
| Clock/reset domain crossings (structural, `nnc cdc`) | clean: no crossing over 7 configuration(s), work/cdc.md |
| Triage | 3 failure(s), 3 analysed: work/triage.md |
| Agent cost | US$3.1469 in 10 calls (A1 0.0617, A12 0.3276, A2 0.0612, A3 0.0375, A4 0.205, A5 0.0648, A6 0.1416, A7 0.8475, A9 1.4) |

## Not verified: gaps of the specification and of the tests

Found by code, no agent: parts of the RTL the specification never names, inputs no test changed (toggle coverage of the top), and what the other configurations of the run set did not check.

- Parameter NumIn: no legal values given; value(s) run: 1, 129, 64.
- Parameter DataWidth: no legal values given; value(s) run: 32.
- Parameter ExtPrio: no legal values given; value(s) run: 0, 1.
- Parameter AxiVldRdy: no legal values given; value(s) run: 0, 1.
- Parameter LockIn: no legal values given; value(s) run: 0, 1.
- Parameter FairArb: no legal values given; value(s) run: 0, 1.
- Checks CHK-001, CHK-002, CHK-003, CHK-004 are written for the default port widths, so they were not checked in NumIn_1.s1, NumIn_129.s1 (only the tests were).
- Test test_chk_008_rr_ignored passes in the default configuration and fails in LockIn_1.s1 (LockIn=1): the test may assume the default configuration, or the RTL is wrong there.
- Test test_regression_random passes in the default configuration and fails in NumIn_1.s1 (NumIn=1); NumIn_129.s1 (NumIn=129): the test may assume the default configuration, or the RTL is wrong there.

## Sign-off conditions

| Condition | State |
|---|---|
| Gates G1-G3 approved | **not met** |
| Interface conformance of the DUT | met |
| Every selected check PASS (no FAIL, NOT_HIT, NOT_RUN) | **not met** — FAIL 1 |
| Every planned check selected | met |
| Every rule in a check or declared not verifiable | met |
| Every run of the run set built and ran | met — 7 runs |
| Mutation run | met |
| Per-requirement mutation score >= 85 % | met — 6 rules with attributed mutants |
| Clock/reset domain crossings: no structural violation (RR-33) | met — clean: no crossing (work/cdc.md) |

## Run set

Every check is merged over these runs: PASS when one run verified it and no run failed it; NOT_VERIFIABLE only when every run declared it so.

| Run | Parameters changed | Defines | Plusargs | Status | Tests | Failing assertions | Not verifiable here |
|---|---|---|---|---|---|---|---|
| base.s1 — the default configuration | defaults | — | — | ran | {'pass': 7} | none | 0 |
| NumIn_1.s1 — NumIn=1: smallest legal value, from the RTL's own check (cc_rr_arb_tree.sv: `ASSERT_INIT(numin_0, NumIn, "Input must be at least one element wide.")) | NumIn=1 | — | — | ran | {'fail': 1, 'pass': 6} | none | 5 |
| NumIn_129.s1 — NumIn=129: larger legal value, from the RTL's own check (cc_rr_arb_tree.sv: `ASSERT_INIT(numin_0, NumIn, "Input must be at least one element wide.")) | NumIn=129 | — | — | ran | {'fail': 1, 'pass': 6} | none | 4 |
| ExtPrio_1.s1 — ExtPrio=1: larger legal value, from the RTL's one-bit type (cc_rr_arb_tree.sv: parameter bit          ExtPrio    = 1'b0) | ExtPrio=1 | — | — | ran | {'pass': 7} | none | 6 |
| AxiVldRdy_1.s1 — AxiVldRdy=1: larger legal value, from the RTL's one-bit type (cc_rr_arb_tree.sv: parameter bit          AxiVldRdy  = 1'b0) | AxiVldRdy=1 | — | — | ran | {'pass': 7} | CHK-003 | 1 |
| LockIn_1.s1 — LockIn=1: larger legal value, from the RTL's one-bit type (cc_rr_arb_tree.sv: parameter bit          LockIn     = 1'b0) | LockIn=1 | — | — | ran | {'fail': 1, 'pass': 6} | none | 0 |
| FairArb_0.s1 — FairArb=0: smallest legal value, from the RTL's one-bit type (cc_rr_arb_tree.sv: parameter bit          FairArb    = 1'b1) | FairArb=0 | — | — | ran | {'pass': 7} | none | 2 |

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
| CHK-001 | assertion | Granted index always points to an active requester | **PASS** | hits 34385, fails 0; hit in 5/5 runs |
| CHK-002 | assertion | Output data matches selected input | **PASS** | hits 33570, fails 0; hit in 5/5 runs |
| CHK-003 | assertion | gnt_o is one-hot at idx_o only on downstream grant | **FAIL** | hits 34385, fails 151; fails in AxiVldRdy_1.s1 |
| CHK-004 | assertion | No starvation of a held request | **PASS** | hits 12617, fails 0; hit in 5/5 runs |
| CHK-005 | test | Full-load round robin rotation and posedge timing | **PASS** | test_chk_005_full_load_rotation; verified in base.s1, NumIn_1.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1, FairArb_0.s1 |
| CHK-006 | test | FairArb jump to next higher request and wrap | **PASS** | test_chk_006_fair_jump_wrap; verified in base.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1 |
| CHK-007 | test | Fair throughput among a random subset of inputs | **PASS** | test_chk_007_fair_subset; verified in base.s1, NumIn_1.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1 |
| CHK-008 | test | rr_i ignored when ExtPrio=0 | **PASS** | test_chk_008_rr_ignored; verified in base.s1, NumIn_1.s1, NumIn_129.s1, AxiVldRdy_1.s1, FairArb_0.s1; stopped early by another check (not counted): test_chk_008_rr_ignored (CHK-004 in LockIn_1.s1) |
| CHK-009 | test | Asynchronous reset of priority state | **PASS** | test_chk_009_async_reset; verified in base.s1, NumIn_1.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1, FairArb_0.s1 |
| CHK-010 | test | Synchronous clear of priority state | **PASS** | test_chk_010_sync_clear; verified in base.s1, NumIn_1.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1, FairArb_0.s1 |

## Requirement traceability (RTM)

| Rule | Spec ref | Statement | Checks | Mutation | Status |
|---|---|---|---|---|---|
| RR-T1.1-01 |  | The arbiter must use non-starving round-robin arbitration, so that input priorities rotate each cycle. | CHK-004:PASS, CHK-005:PASS, CHK-007:PASS | 100.0 % (10/10) | **VERIFIED** |
| RR-T1.2-01 |  | The arbiter must select the input whose index equals the current priority state rr_q when that input's req_i bit is active. | CHK-001:PASS, CHK-005:PASS, CHK-006:PASS | 100.0 % (4/4) | **VERIFIED** |
| RR-T1.2-02 |  | When ExtPrio is 1'b1, the highest-priority index must come from rr_i instead of the internal round-robin counter. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.2-03 |  | When the highest-priority input does not request, the arbiter must select one of the other inputs with an active req_i. | CHK-001:PASS, CHK-003:FAIL | — | **FAILED** |
| RR-T1.2-04 |  | When FairArb is 1'b0, the next priority state must be the current state advanced by one. | not verified: not_applicable_to_dut | 100.0 % (3/3) | **NOT_VERIFIED_BY_SIM** |
| RR-T1.2-05 |  | When FairArb is 1'b1, the next priority state must jump to the next unserved active request with a higher index than the request just served. | CHK-006:PASS | 100.0 % (6/6) | **VERIFIED** |
| RR-T1.2-06 |  | When FairArb is 1'b1 and no higher-index request is pending, the next priority state must wrap to the outstanding request with lower or same priority. | CHK-006:PASS | 100.0 % (7/7) | **VERIFIED** |
| RR-T1.3.3-01 |  | The payload type data_t may be overwritten with a custom type. | not verified: static_or_structural | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.4-02 |  | For static priority arbitration, rr_i may be tied to '0. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.5-01 |  | When AxiVldRdy is 1'b1, the upstream req_i (vld) must not depend on gnt_o (rdy). | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.5-02 |  | When AxiVldRdy is 1'b1, gnt_o may deassert again while the corresponding req_i is still asserted. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.6-01 |  | When LockIn is 1'b1, the arbiter must keep idx_o locked to the winning request until gnt_i grants it. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.7-01 |  | When FairArb is 1'b1, the arbiter must distribute throughput evenly among all active inputs, even when not all inputs request. | CHK-004:PASS, CHK-007:PASS | 100.0 % (7/7) | **VERIFIED** |
| RR-T1.3.8-01 |  | The dependent parameter IdxWidth must not be overwritten. | not verified: static_or_structural | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.3.9-01 |  | The dependent type idx_t must not be overwritten. | not verified: static_or_structural | — | **NOT_VERIFIED_BY_SIM** |
| RR-T1.4.1-01 |  | The arbiter's sequential logic must be triggered on the positive edge of clk_i. | CHK-005:PASS | — | **VERIFIED** |
| RR-T1.4.2-01 |  | The arbiter must reset its state asynchronously when rst_ni is low. | CHK-009:PASS | — | **VERIFIED** |
| RR-T1.4.3-01 |  | The arbiter must clear its state synchronously on the clk_i edge when clr_i is high. | CHK-010:PASS | — | **VERIFIED** |
| RR-T1.4.4-01 |  | When ExtPrio is 1'b0, rr_i must not affect the arbitration result. | CHK-008:PASS | — | **VERIFIED** |
| RR-T1.4.7-01 |  | While req_o is asserted, data_o must equal data_i[idx_o], with idx_o naming the input the data came from. | CHK-002:PASS, CHK-003:FAIL | — | **FAILED** |

## Mutants

| ID | File:line | Operator | Status | Caught by | Rules | Equivalent? |
|---|---|---|---|---|---|---|
| M01 | cc_rr_arb_tree.sv:208 | one_to_zero | killed | test_chk_005_full_load_rotation, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear, test_regres | RR-T1.2-04, RR-T1.1-01, RR-T1.2-01 |  |
| M02 | cc_lzc.sv:95 | eq_to_ne | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_ch | RR-T1.2-05, RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M03 | cc_rr_arb_tree.sv:208 | eq_to_ne | killed | test_chk_005_full_load_rotation, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear, test_regres | RR-T1.2-04, RR-T1.1-01, RR-T1.2-01 |  |
| M04 | cc_rr_arb_tree.sv:182 | zero_to_one | survived |  |  | claimed: lower_idx only matters when upper_empty=1 and a handshake happens (gnt_i && req_o). Then no req_d bit above rr_q is set, and req_o=1 means some req_d bit at or  |
| M05 | cc_lzc.sv:87 | zero_to_one | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored | RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M06 | cc_lzc.sv:76 | one_to_zero | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_ch | RR-T1.2-05, RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M07 | cc_rr_arb_tree.sv:205 | and_to_or | killed | test_chk_005_full_load_rotation, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_010_sync_clear, test_regres | RR-T1.2-05, RR-T1.2-06, RR-T1.2-01, RR-T1.1-01, RR-T1.3.7-01 |  |
| M08 | cc_lzc.sv:76 | eq_to_ne | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_ch | RR-T1.2-05, RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M09 | cc_rr_arb_tree.sv:181 | zero_to_one | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_ch | RR-T1.2-05, RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M10 | cc_lzc.sv:102 | zero_to_one | survived |  |  | claimed: Inside gen_lzc, Width>=2, so NumLevels=$clog2(Width)>=1 and the condition NumLevels>0 is always true. The mutated else-branch constant can never be selected (th |
| M11 | cc_lzc.sv:95 | one_to_zero | killed | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_ch | RR-T1.2-05, RR-T1.2-06, RR-T1.3.7-01, RR-T1.1-01 |  |
| M12 | cc_rr_arb_tree.sv:208 | and_to_or | killed | test_chk_005_full_load_rotation, test_chk_008_rr_ignored, test_chk_010_sync_clear, test_regression_random | RR-T1.2-04, RR-T1.1-01, RR-T1.2-01 |  |

## Not verified by this run

- Formal proof (`nnc config <ip> formal=on`) was not run.
- Domain crossings were checked structurally (synchronizer structure, `nnc cdc`); gray coding and handshake protocols are not proven by that check.
- Sign-off STA, place and route and DFT are outside this flow (docs/SIGNOFF_SCOPE.md); `nnc rtl-check` gives a synthesis estimate of area and the longest combinational path.
- Rules marked NOT_VERIFIED_BY_SIM carry the contract's reason (static, structural, not observable...).
- Only the configurations of the run set above were simulated; code coverage is merged over its runs, each mutant ran in a run that executes its line (FairArb_0.s1, NumIn_129.s1, base.s1).
