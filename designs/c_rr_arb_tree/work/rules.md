# Rules for review (Gate 1)

```
rules in 21: kept 20 (fixed 4), merged 0, rejected 1, unreviewed 0; open questions 5 (raised 6, answered from the documents 1, duplicates 0)
calls: 2 (0 from cache)  cost US$0.0987
```

Approve with `nnc gate approve <design> G1_rules --by <name>` after reading this sheet.

## Open questions (the designer decides: `nnc answer <design> <n> "<decision>" --by <name>`)

1. When the highest-priority input does not request, the spec says a '*random*' other active input is selected. Is the choice deterministic (tree position / next higher index) so a reference model can predict idx_o, or only constrained to some active input? (RR-T1.2-03, RR-T1.1-01) — *The spec only says a '*random*' other active input is selected (T1.2:s4). It does not define a deterministic rule (tree position, next higher index), so a reference model cannot predict idx_o. The designer must say whether the choice is deterministic and give the rule, or confirm that checkers should only require an active input.*
   - **Decision:** none yet
2. What is the reset/clear value of rr_q (e.g. '0)? Without it, the reset and clear scenarios cannot check the arbitration order after reset/clear. (RR-T1.4.2-01, RR-T1.4.3-01) — *The spec defines rst_ni (asynchronous, active low) and clr_i (synchronous, active high) but never gives the value rr_q takes on reset or clear. The designer must specify it (for example '0).*
   - **Decision:** none yet
3. Can LockIn=1 be combined with AxiVldRdy=1? If yes, which takes precedence: the locked idx_o or gnt_o deasserting while req is asserted? (RR-T1.3.6-01, RR-T1.3.5-02) — *The spec describes LockIn and AxiVldRdy separately. It does not say whether they can be enabled together, or which behavior wins (keeping the locked idx_o vs. gnt_o deasserting while req is asserted). The designer must define the legal combination and the precedence.*
   - **Decision:** none yet
4. Does clr_i also release a LockIn lock that is in progress, or only reset the round-robin pointer? (RR-T1.4.3-01, RR-T1.3.6-01) — *clr_i is only described as 'Synchronous clear active high'. The spec does not say whether it releases a LockIn lock in progress, resets rr_q, or both.*
   - **Decision:** none yet
5. For FairArb, what exact fairness metric/tolerance defines 'evenly distributed' throughput (e.g. max grant difference between active inputs over N grants)? (RR-T1.3.7-01, RR-T1.2-05) — *FairArb only 'ensures that throughput gets distributed evenly'. The next-state mechanism is described (jump to the next unserved request with higher index), but no fairness metric or tolerance is given. The designer must define a measurable criterion, such as the maximum grant difference between active inputs over N grants.*
   - **Decision:** none yet

## Questions answered by the documents

- With ExtPrio=1, does the priority still 'rotate each cycle', or is rotation fully determined by rr_i (e.g. static if rr_i is constant)? → With ExtPrio=1 the internal round-robin state is replaced by rr_i, which comes from outside. Priority is therefore fully set by rr_i, and a constant rr_i gives static priority (for example rr_i tied to '0). [T1.2:s3, T1.3.4:s1, T1.3.4:s3]


## c_rr_arb_tree_Design_Specification.md

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| RR-T1.1-01 |  | MUST | interconnect | scenario | The arbiter must use non-starving round-robin arbitration, so that input priorities rotate each cycle. | keep |
| RR-T1.2-01 |  | MUST | interconnect | scenario | The arbiter must select the input whose index equals the current priority state rr_q when that input's req_i bit is active. *(when: The input whose index equals the current priority state rr_q has an active request)* | fix: check assertion->scenario |
| RR-T1.2-02 |  | MUST | interconnect | assertion | When ExtPrio is 1'b1, the highest-priority index must come from rr_i instead of the internal round-robin counter. *(when: ExtPrio is 1'b1)* | keep |
| RR-T1.2-03 |  | MUST | interconnect | assertion | When the highest-priority input does not request, the arbiter must select one of the other inputs with an active req_i. *(when: The highest-priority input has no active request and some other input has an active request)* | keep |
| RR-T1.2-04 |  | MUST | interconnect | scenario | When FairArb is 1'b0, the next priority state must be the current state advanced by one. *(when: FairArb is 1'b0)* | keep |
| RR-T1.2-05 |  | MUST | interconnect | scenario | When FairArb is 1'b1, the next priority state must jump to the next unserved active request with a higher index than the request just served. *(when: FairArb is 1'b1 and a request with a higher index than the current one is outstanding)* | keep |
| RR-T1.2-06 |  | MUST | interconnect | scenario | When FairArb is 1'b1 and no higher-index request is pending, the next priority state must wrap to the outstanding request with lower or same priority. *(when: FairArb is 1'b1, there are no outstanding higher-index requests and there are outstanding requests with lower or same priority)* | keep |
| RR-T1.3.3-01 |  | MAY | system | scenario | The payload type data_t may be overwritten with a custom type. | keep |
| RR-T1.3.4-02 |  | MAY | system | scenario | For static priority arbitration, rr_i may be tied to '0. *(when: ExtPrio is 1'b1 and static priority arbitration is needed)* | keep |
| RR-T1.3.5-01 |  | MUST_NOT | source | assertion | When AxiVldRdy is 1'b1, the upstream req_i (vld) must not depend on gnt_o (rdy). *(when: AxiVldRdy is 1'b1)* | fix: check none->assertion |
| RR-T1.3.5-02 |  | MAY | interconnect | scenario | When AxiVldRdy is 1'b1, gnt_o may deassert again while the corresponding req_i is still asserted. *(when: AxiVldRdy is 1'b1)* | keep |
| RR-T1.3.6-01 |  | MUST | interconnect | assertion | When LockIn is 1'b1, the arbiter must keep idx_o locked to the winning request until gnt_i grants it. *(when: LockIn is 1'b1 and req_o is asserted while gnt_i is low)* | keep |
| RR-T1.3.7-01 |  | MUST | interconnect | scenario | When FairArb is 1'b1, the arbiter must distribute throughput evenly among all active inputs, even when not all inputs request. *(when: FairArb is 1'b1)* | keep |
| RR-T1.3.8-01 |  | MUST_NOT | system | none | The dependent parameter IdxWidth must not be overwritten. | keep |
| RR-T1.3.9-01 |  | MUST_NOT | system | none | The dependent type idx_t must not be overwritten. | keep |
| RR-T1.4.1-01 |  | MUST | interconnect | assertion | The arbiter's sequential logic must be triggered on the positive edge of clk_i. | keep |
| RR-T1.4.2-01 |  | MUST | interconnect | scenario | The arbiter must reset its state asynchronously when rst_ni is low. *(when: rst_ni is low)* | fix: check assertion->scenario |
| RR-T1.4.3-01 |  | MUST | interconnect | scenario | The arbiter must clear its state synchronously on the clk_i edge when clr_i is high. *(when: clr_i is high)* | fix: check assertion->scenario |
| RR-T1.4.4-01 |  | MUST_NOT | interconnect | scenario | When ExtPrio is 1'b0, rr_i must not affect the arbitration result. *(when: ExtPrio is 1'b0)* | keep |
| RR-T1.4.7-01 |  | MUST | interconnect | assertion | While req_o is asserted, data_o must equal data_i[idx_o], with idx_o naming the input the data came from. *(when: req_o is asserted)* | keep |

## Rejected

| ID | Statement | Reason |
|---|---|---|
| RR-T1.3.4-01 | Several arbiters with rotating priorities that work in lock-step may share a common external priority through rr_i. | Usage hint describing an application (lock-step arbiters); no DUT behaviour to verify beyond RR-T1.2-02. |
