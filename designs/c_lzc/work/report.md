# Verification report — c_lzc

Generated 2026-12-03T13:20:37+00:00 by NNC Pipeline.

> **UNREVIEWED RUN.** Gates not approved by a person when this ran: G1_rules, G2_contract, G3_verif_sources. These results are exploratory and cannot be signed off.

## Summary

| Item | Result |
|---|---|
| Rules | 5 — {'NOT_VERIFIED_BY_SIM': 1, 'VERIFIED': 4} |
| Checks | 5 — {'PASS': 5} |
| Tests | {'pass': 2} |
| Integration | OK |
| Code coverage (RTL), line | 100.0 % (14/14 lines); 39 points left out (package code the design does not contain), all points 26.4 % (14/53) |
| Code coverage (RTL), block | 100.0 % (2/2 statement blocks and branch arms); 23 points left out (package code the design does not contain), all points 8.0 % (2/25) |
| Code coverage (RTL), expression | 77.8 % (7/9 condition terms) |
| Code coverage (RTL), toggle | 70.8 % (17/24 bit toggles 0->1 and 1->0) |
| Code coverage (RTL), functional | 100.0 % (18/18 cover points of the specification) |
| Mutation score | 33.3 % (2 killed / 4 survived / 0 not compiled) |
| Coverage target | not requested (`nnc cover <design> --target <n> --metric <m>`) |
| Clock/reset domain crossings (structural, `nnc cdc`) | clean: no crossing over 1 configuration(s), work/cdc.md |
| Triage | no failure to analyse |
| Agent cost | US$1.7866 in 17 calls (A1 0.0329, A12 0.2456, A2 0.0382, A3 0.0233, A4 0.1593, A5 0.0896, A6 0.2386, A7 0.2533, A9 0.7056) |

## Not verified: gaps of the specification and of the tests

Found by code, no agent: parts of the RTL the specification never names, and inputs no test changed (toggle coverage of the top).

- Parameter Width: no legal values given; value(s) run: 2.

## Sign-off conditions

| Condition | State |
|---|---|
| Gates G1-G3 approved | **not met** |
| Interface conformance of the DUT | met |
| Every selected check PASS (no FAIL, NOT_HIT, NOT_RUN) | met |
| Every planned check selected | met |
| Every rule in a check or declared not verifiable | met |
| Mutation run | met |
| Per-requirement mutation score >= 85 % | **not met** — 4 rule(s) below: LZ-T1.1-01, LZ-T1.1-02, LZ-T1.1-03, LZ-T1.1-04 |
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
| CHK-001 | assertion | Leading-zero count for non-zero input | **PASS** | hits 1244, fails 0 |
| CHK-002 | assertion | empty_o asserted for all-zero input | **PASS** | hits 576, fails 0 |
| CHK-003 | assertion | cnt_o = Width-1 for all-zero input | **PASS** | hits 576, fails 0 |
| CHK-004 | assertion | empty_o deasserted for non-zero input | **PASS** | hits 1244, fails 0 |
| CHK-005 | test | Exhaustive input sweep (leading-zero mode) | **PASS** | test_chk_005_exhaustive_sweep, test_regression_random |

## Requirement traceability (RTM)

| Rule | Spec ref | Statement | Checks | Mutation | Status |
|---|---|---|---|---|---|
| LZ-T1.1-01 |  | cnt_o must equal the number of trailing zeros of in_i counted from the LSB. | not verified: not_applicable_to_dut | 50.0 % (2/4) **below** | **NOT_VERIFIED_BY_SIM** |
| LZ-T1.1-02 |  | cnt_o must equal the number of leading zeros of in_i counted from the MSB. | CHK-001:PASS, CHK-005:PASS | 33.3 % (2/6) **below** | **VERIFIED** |
| LZ-T1.1-03 |  | empty_o must be asserted when in_i contains no bit set to one. | CHK-002:PASS, CHK-005:PASS | 0.0 % (0/1) **below** | **VERIFIED** |
| LZ-T1.1-04 |  | cnt_o must equal the maximum number of zeros minus 1, i.e. the in_i width minus 1. | CHK-003:PASS, CHK-005:PASS | 33.3 % (2/6) **below** | **VERIFIED** |
| LZ-T1.1-05 |  | empty_o must not be asserted when any bit of in_i is one. | CHK-004:PASS, CHK-005:PASS | — | **VERIFIED** |

## Mutants

| ID | File:line | Operator | Status | Caught by | Rules | Equivalent? |
|---|---|---|---|---|---|---|
| M01 | cc_lzc.sv:76 | eq_to_ne | killed | CHK-001, CHK-003, test_chk_005_exhaustive_sweep, test_regression_random | LZ-T1.1-02, LZ-T1.1-04, LZ-T1.1-01 |  |
| M02 | cc_lzc.sv:102 | zero_to_one | survived |  | LZ-T1.1-04, LZ-T1.1-02 | claimed: In gen_lzc, Width>=2, so NumLevels=$clog2(Width)>=1. The condition NumLevels>0 is therefore always true and the mutated else constant is never selected. Width=1 |
| M03 | cc_lzc.sv:76 | one_to_zero | killed | CHK-001, CHK-003, test_chk_005_exhaustive_sweep, test_regression_random | LZ-T1.1-02, LZ-T1.1-04, LZ-T1.1-01 |  |
| M04 | cc_lzc.sv:95 | eq_to_ne | survived |  | LZ-T1.1-02, LZ-T1.1-04, LZ-T1.1-01 | claimed: Line 95 is in g_not_last_level, which is only generated when NumLevels>1 (Width>2). With the contract's Width=2, NumLevels=1, so this logic does not exist in th |
| M05 | cc_lzc.sv:87 | zero_to_one | survived |  | LZ-T1.1-03, LZ-T1.1-04, LZ-T1.1-02 | claimed: g_out_of_range needs k*2 > Width-1 at the last level. With Width=2 the only node is k=0, which takes g_reduce, so line 87 is never generated. For non-power-of-t |
| M06 | cc_lzc.sv:95 | one_to_zero | survived |  | LZ-T1.1-02, LZ-T1.1-04, LZ-T1.1-01 | claimed: Same as M04: line 95 is only generated for Width>2 (NumLevels>1). With Width=2 it is absent, so no stimulus can show a difference at the ports. |

## Not verified by this run

- Formal proof (`nnc config <ip> formal=on`) was not run.
- Domain crossings were checked structurally (synchronizer structure, `nnc cdc`); gray coding and handshake protocols are not proven by that check.
- Sign-off STA, place and route and DFT are outside this flow (docs/SIGNOFF_SCOPE.md); `nnc rtl-check` gives a synthesis estimate of area and the longest combinational path.
- Rules marked NOT_VERIFIED_BY_SIM carry the contract's reason (static, structural, not observable...).
- Only the default parameter configuration was simulated (no run_set.json).
