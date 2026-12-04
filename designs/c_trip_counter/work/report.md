# Verification report — c_trip_counter

Generated 2026-12-03T13:21:25+00:00 by NNC Pipeline.

> **UNREVIEWED RUN.** Gates not approved by a person when this ran: G1_rules, G2_contract, G3_verif_sources. These results are exploratory and cannot be signed off.

## Summary

| Item | Result |
|---|---|
| Rules | 9 — {'FAILED': 2, 'NOT_VERIFIED_BY_SIM': 1, 'VERIFIED': 6} |
| Checks | 10 — {'FAIL': 1, 'PASS': 9} |
| Tests | {'pass': 5} |
| Integration | OK |
| Code coverage (RTL), line | 74.2 % (23/31 lines) |
| Code coverage (RTL), block | 81.8 % (9/11 statement blocks and branch arms) |
| Code coverage (RTL), expression | 100.0 % (5/5 condition terms) |
| Code coverage (RTL), toggle | 80.9 % (76/94 bit toggles 0->1 and 1->0) |
| Code coverage (RTL), functional | 83.3 % (25/30 cover points of the specification) |
| Mutation score | 100.0 % (4 killed / 0 survived / 0 not compiled) |
| Coverage target | not requested (`nnc cover <design> --target <n> --metric <m>`) |
| Clock/reset domain crossings (structural, `nnc cdc`) | clean: no crossing over 1 configuration(s), work/cdc.md |
| Triage | 1 failure(s), 1 analysed: work/triage.md |
| Agent cost | US$1.2878 in 14 calls (A1 0.0494, A12 0.0886, A2 0.0724, A3 0.0404, A4 0.1213, A5 0.0641, A6 0.1196, A7 0.2261, A9 0.5061) |

## Not verified: gaps of the specification and of the tests

Found by code, no agent: parts of the RTL the specification never names, inputs no test changed (toggle coverage of the top), and what the other configurations of the run set did not check.

- The specification never names these ports, so their behaviour may be unchecked: clr_i.
- Parameter Width: not named in the specification and no legal values given; value(s) run: 4.
- Input clr_i kept one value in every test: its effect was never exercised.

## Sign-off conditions

| Condition | State |
|---|---|
| Gates G1-G3 approved | **not met** |
| Interface conformance of the DUT | met |
| Every selected check PASS (no FAIL, NOT_HIT, NOT_RUN) | **not met** — FAIL 1 |
| Every planned check selected | met |
| Every rule in a check or declared not verifiable | met |
| Mutation run | met |
| Per-requirement mutation score >= 85 % | met — 6 rules with attributed mutants |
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
| CHK-001 | assertion | last_o flags the last iteration | **PASS** | hits 1978, fails 0 |
| CHK-002 | assertion | trip_o is en_i during the last iteration | **PASS** | hits 1978, fails 0 |
| CHK-003 | assertion | Counter resets to 0 after a trip | **PASS** | hits 606, fails 0 |
| CHK-004 | assertion | Step adds delta_i when not on the last iteration | **FAIL** | hits 584, fails 1 |
| CHK-005 | assertion | Counter holds when en_i is low | **PASS** | hits 788, fails 0 |
| CHK-006 | assertion | Reset starts the count at 0 | **PASS** | hits 143, fails 0 |
| CHK-007 | test | Basic loop with en_i always high, several trips | **PASS** | test_chk_007_basic_loop |
| CHK-008 | test | Random en_i gaps step one iteration per en_i | **PASS** | test_chk_008_random_en_gaps |
| CHK-009 | test | Loop tracking with delta_i=incr and bound_i=(N-1)*incr | **PASS** | test_chk_009_loop_tracking |
| CHK-010 | test | Reset in the middle of a loop | **PASS** | test_chk_010_reset_mid_loop |

## Requirement traceability (RTM)

| Rule | Spec ref | Statement | Checks | Mutation | Status |
|---|---|---|---|---|---|
| TC-T1-01 |  | The cc_trip_counter must automatically reset its count when it reaches the specified bound (trips), without needing an external reset. | CHK-002:PASS, CHK-003:PASS, CHK-007:PASS, CHK-009:PASS | 100.0 % (4/4) | **VERIFIED** |
| TC-T2-01 |  | q_o must track the inner loop variable j, starting at 0 and incrementing by delta_i each step up to bound_i. | CHK-004:FAIL, CHK-006:PASS, CHK-007:PASS, CHK-009:PASS, CHK-010:PASS | 100.0 % (4/4) | **FAILED** |
| TC-T2-02 |  | Each assertion of en_i must step the counter by one loop iteration, advancing q_o by delta_i. | CHK-004:FAIL, CHK-005:PASS, CHK-007:PASS, CHK-008:PASS | 100.0 % (4/4) | **FAILED** |
| TC-T2-03 |  | last_o must be asserted when the counter reaches the last iteration of the loop bounded by bound_i. | CHK-001:PASS, CHK-007:PASS, CHK-008:PASS | 100.0 % (2/2) | **VERIFIED** |
| TC-T2-04 |  | trip_o must be asserted when en_i steps the loop during the last iteration, i.e. while last_o is asserted. | CHK-002:PASS, CHK-007:PASS, CHK-008:PASS | 100.0 % (2/2) | **VERIFIED** |
| TC-T2-05 |  | After stepping during the last iteration, the counter must reset so that q_o returns to its initial value of 0. | CHK-003:PASS, CHK-007:PASS, CHK-008:PASS | 100.0 % (1/1) | **VERIFIED** |
| TC-T3-01 |  | The bound input j_bound must be chosen so the counter, stepping by j_incr, lands exactly on j_bound on the last iteration. | CHK-007:PASS, CHK-009:PASS | — | **VERIFIED** |
| TC-T3-02 |  | The CounterExceedsBound assertion must fire when the counter sequence, stepping by j_incr, does not land exactly on j_bound and exceeds it. | not verified: not_observable_at_interface | — | **NOT_VERIFIED_BY_SIM** |
| TC-T3-03 |  | To track a loop with increment incr and N iterations, delta_i should be set to incr and bound_i to (N-1)*incr. | CHK-009:PASS | — | **VERIFIED** |

## Mutants

| ID | File:line | Operator | Status | Caught by | Rules | Equivalent? |
|---|---|---|---|---|---|---|
| M01 | cc_delta_counter.sv:60 | negate_if | killed | CHK-005, test_chk_007_basic_loop, test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_chk_010_reset_mid_loop,  | TC-T2-02, TC-T2-01, TC-T1-01 |  |
| M02 | cc_trip_counter.sv:78 | and_to_or | killed | CHK-002, test_chk_007_basic_loop, test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_chk_010_reset_mid_loop,  | TC-T2-04, TC-T2-02, TC-T2-05, TC-T2-01, TC-T1-01 |  |
| M03 | cc_trip_counter.sv:77 | eq_to_ne | killed | CHK-001, test_chk_007_basic_loop, test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_chk_010_reset_mid_loop,  | TC-T2-03, TC-T2-04, TC-T1-01, TC-T2-02, TC-T2-01 |  |
| M04 | cc_delta_counter.sv:61 | negate_if | killed | test_chk_007_basic_loop, test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_chk_010_reset_mid_loop, test_regr | TC-T2-02, TC-T2-01, TC-T1-01, TC-T2-03 |  |

## Not verified by this run

- Formal proof (`nnc config <ip> formal=on`) was not run.
- Domain crossings were checked structurally (synchronizer structure, `nnc cdc`); gray coding and handshake protocols are not proven by that check.
- Sign-off STA, place and route and DFT are outside this flow (docs/SIGNOFF_SCOPE.md); `nnc rtl-check` gives a synthesis estimate of area and the longest combinational path.
- Rules marked NOT_VERIFIED_BY_SIM carry the contract's reason (static, structural, not observable...).
- Only the default parameter configuration was simulated (no run_set.json).
