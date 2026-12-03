# Bug benchmark — c_lzc

Each row is a hand-written RTL fault run against the approved tests and checkers. *Caught* means a test or check fails that passes on the unmodified RTL. The triage verdict is the most frequent cause given by the triage agent for the new failures (A = RTL wrong).

**Detection:** 3/3 (100.0 %) · triage not run

| Bug | Fault | Spec | Caught | New failures | Triage verdict |
|---|---|---|---|---|---|
| LZ1 | leading mode forgets to reverse the input (`cc_lzc.sv`) | leading zeros are counted from the MSB | **yes** | test_chk_005_exhaustive_sweep, test_regression_random, CHK-001 | — |
| LZ2 | empty flag with the wrong polarity (`cc_lzc.sv`) | empty_o when no bit is one | **yes** | test_chk_005_exhaustive_sweep, test_regression_random, CHK-002, CHK-004 | — |
| LZ3 | a pair is 'present' only when both bits are one (`cc_lzc.sv`) | empty_o only when the input has no one | **yes** | test_chk_005_exhaustive_sweep, test_regression_random, CHK-004 | — |
