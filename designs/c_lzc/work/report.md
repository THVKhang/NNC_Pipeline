# Verification report — c_lzc

Generated 2026-12-07T13:20:53+00:00 by NNC Pipeline.

> **UNREVIEWED RUN.** Gates not approved by a person when this ran: G1_rules, G2_contract, G3_verif_sources. These results are exploratory and cannot be signed off.

## Summary

| Item | Result |
|---|---|
| Rules | 5 — {'FAILED': 4, 'NOT_VERIFIED_BY_SIM': 1} |
| Checks | 5 — {'FAIL': 1, 'PASS': 4} |
| Tests | {'fail': 2} |
| Run set | 3 runs in 3 configurations (base, Width_1, Width_5); primary base.s1 |
| Integration | OK |
| Code coverage (RTL), line | 100.0 % (35/35 lines); 117 points left out (package code the design does not contain), all points 23.0 % (35/152) |
| Code coverage (RTL), block | 100.0 % (4/4 statement blocks and branch arms); 69 points left out (package code the design does not contain), all points 5.5 % (4/73) |
| Code coverage (RTL), expression | 88.1 % (37/42 condition terms) |
| Code coverage (RTL), toggle | 56.6 % (86/152 bit toggles 0->1 and 1->0) |
| Code coverage (RTL), functional | 100.0 % (18/18 cover points of the specification) |
| Mutation score | 83.3 % (5 killed / 1 survived / 0 not compiled) |
| Coverage target | not requested (`nnc cover <design> --target <n> --metric <m>`) |
| Clock/reset domain crossings (structural, `nnc cdc`) | clean: no crossing over 3 configuration(s), work/cdc.md |
| Triage | 2 failure(s), 0 analysed: work/triage.md |
| Agent cost | US$1.7866 in 17 calls (A1 0.0329, A12 0.2456, A2 0.0382, A3 0.0233, A4 0.1593, A5 0.0896, A6 0.2386, A7 0.2533, A9 0.7056) |

## Not verified: gaps of the specification and of the tests

Found by code, no agent: parts of the RTL the specification never names, inputs no test changed (toggle coverage of the top), and what the other configurations of the run set did not check.

- Parameter Width: no legal values given; value(s) run: 1, 2, 5.
- Checks CHK-001, CHK-002, CHK-003, CHK-004 are written for the default port widths, so they were not checked in Width_1.s1, Width_5.s1 (only the tests were).
- Test test_chk_005_exhaustive_sweep passes in the default configuration and fails in Width_1.s1 (Width=1): the test may assume the default configuration, or the RTL is wrong there.
- Test test_regression_random passes in the default configuration and fails in Width_1.s1 (Width=1): the test may assume the default configuration, or the RTL is wrong there.

## Sign-off conditions

| Condition | State |
|---|---|
| Gates G1-G3 approved | **not met** |
| Interface conformance of the DUT | met |
| Every selected check PASS (no FAIL, NOT_HIT, NOT_RUN) | **not met** — FAIL 1 |
| Every planned check selected | met |
| Every rule in a check or declared not verifiable | met |
| Every run of the run set built and ran | met — 3 runs |
| Mutation run | met |
| Per-requirement mutation score >= 85 % | met — 0 rules with attributed mutants |
| Clock/reset domain crossings: no structural violation (RR-33) | met — clean: no crossing (work/cdc.md) |

## Run set

Every check is merged over these runs: PASS when one run verified it and no run failed it; NOT_VERIFIABLE only when every run declared it so.

| Run | Parameters changed | Defines | Plusargs | Status | Tests | Failing assertions | Not verifiable here |
|---|---|---|---|---|---|---|---|
| base.s1 — the default configuration | defaults | — | — | ran | {'pass': 2} | none | 0 |
| Width_1.s1 — Width=1: smallest legal value, from the RTL's own check (cc_lzc.sv: `ASSERT_INIT(width_0, Width > 0, "input must be at least one bit wide")) | Width=1 | — | — | ran | {'fail': 2} | none | 4 |
| Width_5.s1 — Width=5: larger legal value, from the RTL's own check (cc_lzc.sv: `ASSERT_INIT(width_0, Width > 0, "input must be at least one bit wide")) | Width=5 | — | — | ran | {'pass': 2} | none | 4 |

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
| CHK-001 | assertion | Leading-zero count for non-zero input | **PASS** | hits 1244, fails 0; hit in 1/1 runs |
| CHK-002 | assertion | empty_o asserted for all-zero input | **PASS** | hits 576, fails 0; hit in 1/1 runs |
| CHK-003 | assertion | cnt_o = Width-1 for all-zero input | **PASS** | hits 576, fails 0; hit in 1/1 runs |
| CHK-004 | assertion | empty_o deasserted for non-zero input | **PASS** | hits 1244, fails 0; hit in 1/1 runs |
| CHK-005 | test | Exhaustive input sweep (leading-zero mode) | **FAIL** | test_chk_005_exhaustive_sweep, test_regression_random; failed in Width_1.s1 |

## Requirement traceability (RTM)

| Rule | Spec ref | Statement | Checks | Mutation | Status |
|---|---|---|---|---|---|
| LZ-T1.1-01 |  | cnt_o must equal the number of trailing zeros of in_i counted from the LSB. | not verified: not_applicable_to_dut | — | **NOT_VERIFIED_BY_SIM** |
| LZ-T1.1-02 |  | cnt_o must equal the number of leading zeros of in_i counted from the MSB. | CHK-001:PASS, CHK-005:FAIL | — | **FAILED** |
| LZ-T1.1-03 |  | empty_o must be asserted when in_i contains no bit set to one. | CHK-002:PASS, CHK-005:FAIL | — | **FAILED** |
| LZ-T1.1-04 |  | cnt_o must equal the maximum number of zeros minus 1, i.e. the in_i width minus 1. | CHK-003:PASS, CHK-005:FAIL | — | **FAILED** |
| LZ-T1.1-05 |  | empty_o must not be asserted when any bit of in_i is one. | CHK-004:PASS, CHK-005:FAIL | — | **FAILED** |

## Mutants

| ID | File:line | Operator | Status | Caught by | Rules | Equivalent? |
|---|---|---|---|---|---|---|
| M01 | cc_lzc.sv:76 | eq_to_ne | killed | CHK-001, CHK-003, test_chk_005_exhaustive_sweep, test_regression_random |  |  |
| M02 | cc_lzc.sv:102 | zero_to_one | survived |  |  |  |
| M03 | cc_lzc.sv:76 | one_to_zero | killed | CHK-001, CHK-003, test_chk_005_exhaustive_sweep, test_regression_random |  |  |
| M04 | cc_lzc.sv:95 | eq_to_ne | killed | test_chk_005_exhaustive_sweep, test_regression_random |  |  |
| M05 | cc_lzc.sv:87 | zero_to_one | killed | test_chk_005_exhaustive_sweep, test_regression_random |  |  |
| M06 | cc_lzc.sv:95 | one_to_zero | killed | test_chk_005_exhaustive_sweep, test_regression_random |  |  |

## Not verified by this run

- Formal proof (`nnc config <ip> formal=on`) was not run.
- Domain crossings were checked structurally (synchronizer structure, `nnc cdc`); gray coding and handshake protocols are not proven by that check.
- Sign-off STA, place and route and DFT are outside this flow (docs/SIGNOFF_SCOPE.md); `nnc rtl-check` gives a synthesis estimate of area and the longest combinational path.
- Rules marked NOT_VERIFIED_BY_SIM carry the contract's reason (static, structural, not observable...).
- Only the configurations of the run set above were simulated; code coverage is merged over its runs, each mutant ran in a run that executes its line (Width_5.s1, base.s1).
