# Bug benchmark — c_rr_arb_tree

Each row is a hand-written RTL fault run against the approved tests and checkers. *Caught* means a test or check fails that passes on the unmodified RTL. The triage verdict is the most frequent cause given by the triage agent for the new failures (A = RTL wrong).

**Detection:** 6/6 (100.0 %) · triage not run

| Bug | Fault | Spec | Caught | New failures | Triage verdict |
|---|---|---|---|---|---|
| RR1 | data of the other input of a leaf pair (`cc_rr_arb_tree.sv`) | data_o is the data of the granted input | **yes** | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear … | — |
| RR2 | priority never rotates (`cc_rr_arb_tree.sv`) | round robin: the priorities rotate, no input starves | **yes** | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear … | — |
| RR3 | grant out without grant in (`cc_rr_arb_tree.sv`) | an input is granted only when the output request is granted | **yes** | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear … | — |
| RR4 | synchronous clear ignored by the priority state (`cc_rr_arb_tree.sv`) | clr_i: synchronous clear active high | **yes** | test_chk_010_sync_clear, test_regression_random | — |
| RR5 | fair arbitration keeps the served input first (`cc_rr_arb_tree.sv`) | FairArb: the next state jumps to the next unserved request with higher index | **yes** | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear … | — |
| RR6 | wrong upper index bit (`cc_rr_arb_tree.sv`) | idx_o is the index of the input the data came from | **yes** | test_chk_005_full_load_rotation, test_chk_006_fair_jump_wrap, test_chk_007_fair_subset, test_chk_008_rr_ignored, test_chk_009_async_reset, test_chk_010_sync_clear … | — |
