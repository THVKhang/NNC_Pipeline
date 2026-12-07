# Extracted rules - c_rr_arb_tree_Design_Specification.md

```
rules: 21  by strength {'MUST': 13, 'MAY': 4, 'MUST_NOT': 4}  by check {'scenario': 10, 'assertion': 8, 'none': 3}
normative sentences: 5  cited 3  skipped 2  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 1 (0 from cache)  cost US$0.0617  tokens in 6304 out 3597
```


## T1.1 Description

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.1-01 | MUST | interconnect | scenario | The arbiter must use non-starving round-robin arbitration, so that input priorities rotate each cycle. | T1.1:s1 (p9) |

## T1.2 Fair vs. unfair Arbitration

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.2-01 | MUST | interconnect | assertion | The arbiter must select the input whose index equals the current priority state rr_q when that input's req_i bit is active. *(when: The input whose index equals the current priority state rr_q has an active request)* | T1.2:s2, T1.2:s3 (p14) |
| RR-T1.2-02 | MUST | interconnect | assertion | When ExtPrio is 1'b1, the highest-priority index must come from rr_i instead of the internal round-robin counter. *(when: ExtPrio is 1'b1)* | T1.2:s3, T1.3.4:s1 (p14) |
| RR-T1.2-03 | MUST | interconnect | assertion | When the highest-priority input does not request, the arbiter must select one of the other inputs with an active req_i. *(when: The highest-priority input has no active request and some other input has an active request)* | T1.2:s4 (p14) |
| RR-T1.2-04 | MUST | interconnect | scenario | When FairArb is 1'b0, the next priority state must be the current state advanced by one. *(when: FairArb is 1'b0)* | T1.2:s5, T1.2:s6 (p14) |
| RR-T1.2-05 | MUST | interconnect | scenario | When FairArb is 1'b1, the next priority state must jump to the next unserved active request with a higher index than the request just served. *(when: FairArb is 1'b1 and a request with a higher index than the current one is outstanding)* | T1.2:s9, T1.2:s12 (p23) |
| RR-T1.2-06 | MUST | interconnect | scenario | When FairArb is 1'b1 and no higher-index request is pending, the next priority state must wrap to the outstanding request with lower or same priority. *(when: FairArb is 1'b1, there are no outstanding higher-index requests and there are outstanding requests with lower or same priority)* | T1.2:s13 (p23) |

## T1.3.3 parameter type data_t = logic [DataWidth-1:0]

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.3-01 | MAY | system | scenario | The payload type data_t may be overwritten with a custom type. | T1.3.3:s1 (p53) |

## T1.3.4 parameter bit ExtPrio = 1'b0

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.4-01 | MAY | system | scenario | Several arbiters with rotating priorities that work in lock-step may share a common external priority through rr_i. *(when: ExtPrio is 1'b1)* | T1.3.4:s2 (p57) |
| RR-T1.3.4-02 | MAY | system | scenario | For static priority arbitration, rr_i may be tied to '0. *(when: ExtPrio is 1'b1 and static priority arbitration is needed)* | T1.3.4:s3 (p57) |

## T1.3.5 parameter bit AxiVldRdy = 1'b0

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.5-01 | MUST_NOT | source | none | When AxiVldRdy is 1'b1, the upstream req_i (vld) must not depend on gnt_o (rdy). *(when: AxiVldRdy is 1'b1)* | T1.3.5:s1, T1.3.5:s2 (p66) |
| RR-T1.3.5-02 | MAY | interconnect | scenario | When AxiVldRdy is 1'b1, gnt_o may deassert again while the corresponding req_i is still asserted. *(when: AxiVldRdy is 1'b1)* | T1.3.5:s2 (p66) |

## T1.3.6 parameter bit LockIn = 1'b0

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.6-01 | MUST | interconnect | assertion | When LockIn is 1'b1, the arbiter must keep idx_o locked to the winning request until gnt_i grants it. *(when: LockIn is 1'b1 and req_o is asserted while gnt_i is low)* | T1.3.6:s1, T1.3.6:s2 (p75) |

## T1.3.7 parameter bit FairArb = 1'b1

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.7-01 | MUST | interconnect | scenario | When FairArb is 1'b1, the arbiter must distribute throughput evenly among all active inputs, even when not all inputs request. *(when: FairArb is 1'b1)* | T1.3.7:s1 (p84) |

## T1.3.8 localparam int unsigned IdxWidth = (NumIn > 32'd1) ? unsigned'($clog2(NumIn)) : 32'd1

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.8-01 | MUST_NOT | system | none | The dependent parameter IdxWidth must not be overwritten. | T1.3.8:s1 (p90) |

## T1.3.9 localparam type idx_t = logic [IdxWidth-1:0]

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.3.9-01 | MUST_NOT | system | none | The dependent type idx_t must not be overwritten. | T1.3.9:s1 (p95) |

## T1.4.1 input logic clk_i

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.4.1-01 | MUST | interconnect | assertion | The arbiter's sequential logic must be triggered on the positive edge of clk_i. | T1.4.1:s1 (p103) |

## T1.4.2 input logic rst_ni

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.4.2-01 | MUST | interconnect | assertion | The arbiter must reset its state asynchronously when rst_ni is low. *(when: rst_ni is low)* | T1.4.2:s1 (p107) |

## T1.4.3 input logic clr_i

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.4.3-01 | MUST | interconnect | assertion | The arbiter must clear its state synchronously on the clk_i edge when clr_i is high. *(when: clr_i is high)* | T1.4.3:s1 (p111) |

## T1.4.4 input idx_t rr_i

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.4.4-01 | MUST_NOT | interconnect | scenario | When ExtPrio is 1'b0, rr_i must not affect the arbitration result. *(when: ExtPrio is 1'b0)* | T1.4.4:s2 (p115) |

## T1.4.7 input data_t [NumIn-1:0] data_i

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RR-T1.4.7-01 | MUST | interconnect | assertion | While req_o is asserted, data_o must equal data_i[idx_o], with idx_o naming the input the data came from. *(when: req_o is asserted)* | T1.4.7:s1, T1.4.10:s1, T1.4.11:s1 (p127) |
