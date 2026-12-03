# Bug benchmark — c_trip_counter

Each row is a hand-written RTL fault run against the approved tests and checkers. *Caught* means a test or check fails that passes on the unmodified RTL. The triage verdict is the most frequent cause given by the triage agent for the new failures (A = RTL wrong).

**Detection:** 2/3 (66.7 %) · triage not run

| Bug | Fault | Spec | Caught | New failures | Triage verdict |
|---|---|---|---|---|---|
| TC1 | trips without a step (`cc_trip_counter.sv`) | trip_o when stepping during the last iteration | **yes** | test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_regression_random, CHK-002, CHK-005 | — |
| TC2 | clear input ignored (`cc_trip_counter.sv`) | clr_i clears the counter | no | — | — |
| TC3 | steps by one instead of delta_i (`cc_delta_counter.sv`) | q_o advances by delta_i | **yes** | test_chk_008_random_en_gaps, test_chk_009_loop_tracking, test_regression_random | — |
