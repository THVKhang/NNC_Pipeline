# Bug benchmark — c_pcpi_mul

Each row is a hand-written RTL fault run against the approved tests and checkers. *Caught* means a test or check fails that passes on the unmodified RTL. The triage verdict is the most frequent cause given by the triage agent for the new failures (A = RTL wrong).

**Detection:** 4/4 (100.0 %) · triage not run

| Bug | Fault | Spec | Caught | New failures | Triage verdict |
|---|---|---|---|---|---|
| PM1 | MULH returns the low half (`picorv32.v`) | MULH* return the upper 32 bits | **yes** | test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_high_low_sequence, test_chk_008_wait_handshake, test_regression_random | — |
| PM2 | MULHU decoded as signed MULH (`picorv32.v`) | MULHU treats both operands as unsigned | **yes** | test_chk_005_mulhu_unsigned, test_chk_007_high_low_sequence, test_chk_008_wait_handshake, test_regression_random | — |
| PM3 | one multiply step short (`picorv32.v`) | MUL returns the low 32 bits | **yes** | test_chk_003_mul_low, test_chk_007_high_low_sequence, test_chk_008_wait_handshake, test_regression_random | — |
| PM4 | start without edge detection (`picorv32.v`) | one result per instruction | **yes** | test_chk_003_mul_low, test_chk_004_mulh_signed, test_chk_005_mulhu_unsigned, test_chk_006_mulhsu_mixed, test_chk_007_high_low_sequence, test_chk_008_wait_handshake … | — |
