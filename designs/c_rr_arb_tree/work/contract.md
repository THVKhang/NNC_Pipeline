# Verification contract (Gate 2)

```
interface: 11 ports, 6 parameters, clock clk_i, reset {'name': 'rst_ni', 'active_low': True}
checks: 10 {'assertion': 4, 'test': 6}  rules 20: in checks 11, not verified 9, uncovered 0 (after first pass 0), unknown IDs 0
calls: 1 (0 cached)  cost US$0.205
```

> **UNREVIEWED:** built while G1_rules was not approved.

## Interface

| Port | Dir | Width | Type |
|---|---|---|---|
| clk_i | input | 1 | Clock |
| rst_ni | input | 1 | Reset (asynchronous, active low) |
| clr_i | input | 1 | Data |
| rr_i | input | 6 | Data |
| req_i | input | 64 | Data |
| gnt_o | output | 64 | Data |
| data_i | input | 2048 | Data |
| req_o | output | 1 | Data |
| gnt_i | input | 1 | Data |
| data_o | output | 32 | Data |
| idx_o | output | 6 | Data |

## Checks

| ID | Kind | Group | Title | Rules | Behavior / expected |
|---|---|---|---|---|---|
| CHK-001 | assertion | arb | Granted index always points to an active requester | RR-T1.2-03, RR-T1.2-01 | At every rising edge of clk_i with rst_ni=1: if req_i != 0 then req_o=1 and req_i[idx_o]=1 (combinational, same cycle). If req_i == 0 then req_o=0. |
| CHK-002 | assertion | arb | Output data matches selected input | RR-T1.4.7-01 | At every rising edge of clk_i with rst_ni=1: if req_o=1 then data_o == data_i[idx_o*32 +: 32] (DataWidth=32), same cycle. |
| CHK-003 | assertion | arb | gnt_o is one-hot at idx_o only on downstream grant | RR-T1.2-03, RR-T1.4.7-01 | At every rising edge of clk_i with rst_ni=1: if req_o=1 and gnt_i=1 then gnt_o has exactly one bit set and that bit is gnt_o[idx_o]; otherwise gnt_o == 0. Same cycle, no delay. |
| CHK-004 | assertion | arb | No starvation of a held request | RR-T1.1-01, RR-T1.3.7-01 | For every k in 0..63: if req_i[k] rises to 1 at a rising edge of clk_i and stays 1 until gnt_o[k]=1 (with rst_ni=1 and clr_i=0 throughout), then gnt_o[k]=1 at a rising edge at or before the 64th rising edge (counted from that point) where req_o=1 and gnt_i=1. |
| CHK-005 | test | arb | Full-load round robin rotation and posedge timing | RR-T1.1-01, RR-T1.2-01, RR-T1.4.1-01 | With all inputs requesting and the downstream granting every cycle, the priority rotates by one each cycle and idx_o changes only after rising edges of clk_i. — STIMULUS: Apply reset (rst_ni=0 then 1), clr_i=0, rr_i=0. Drive req_i = all 64 ones, distinct data_i words per input, gnt_i=1 for 130 cycles. Inputs only changed away from the rising edge; sample idx_o just before each rising edge and also at the falling edge. — EXPECTED: idx_o at consecutive rising edges is 0,1,2,...,63,0,1,... (each cycle +1 modulo 64); gnt_o = one-hot(idx_o) every cycle; each input granted exactly twice in the first 128 cycles. idx_o value at the falling edge equals the value just before the next rising edge (no change between rising edges). Then hold gnt_i=0 for 5 cycles: idx_o stays constant over those 5 cycles and gnt_o=0. |
| CHK-006 | test | arb | FairArb jump to next higher request and wrap | RR-T1.2-05, RR-T1.2-06, RR-T1.2-01 | With FairArb=1 the next priority jumps to the next higher-index outstanding request, and wraps to the lowest outstanding request (or the same one) when no higher request exists. — STIMULUS: After reset, clr_i=0, gnt_i=1 every cycle. Phase A: req_i bits {3,10,40} held constant for 12 cycles. Phase B: req_i = {5} only for 4 cycles. Phase C: during a cycle in which idx_o=40 with req_i={3,10,40}, change req_i for the following cycles to {3,5,40}. — EXPECTED: Phase A: from the 2nd grant on, the granted index sequence (idx_o at edges with gnt_i=1) is the cyclic ascending order 3,10,40,3,10,40,... (each granted index is the next higher element of the request set after the previous one, wrapping to 3 after 40). Phase B: idx_o=5 and gnt_o[5]=1 in every cycle (wrap to the same index). Phase C: the grant after 40 goes to 3, then 5, then 40. |
| CHK-007 | test | arb | Fair throughput among a random subset of inputs | RR-T1.3.7-01, RR-T1.1-01 | Throughput is evenly distributed among active inputs when only some inputs request. — STIMULUS: After reset, for 20 windows: pick a random non-empty subset S of the 64 inputs, hold req_i = S for 4*\|S\|+1 handshakes; gnt_i random (50%). Sources keep req_i[k]=1 until granted (legal AxiVldRdy=0 behavior). — EXPECTED: Within each window, after the first handshake (req_o=1 and gnt_i=1), every block of \|S\| consecutive handshakes grants each member of S exactly once, in cyclic ascending index order; no index outside S is ever granted. CHK-001..CHK-004 pass throughout. |
| CHK-008 | test | arb | rr_i ignored when ExtPrio=0 | RR-T1.4.4-01 | With ExtPrio=0, rr_i has no effect on idx_o, gnt_o, req_o or data_o. — STIMULUS: Run a fixed random sequence of req_i, data_i, gnt_i (sources hold requests until granted) for 500 cycles after reset with rr_i=0; reset and replay the identical sequence with rr_i randomized every cycle (including mid-cycle changes). — EXPECTED: The cycle-by-cycle values of idx_o, gnt_o, req_o and data_o are identical in both runs. |
| CHK-009 | test | reset | Asynchronous reset of priority state | RR-T1.4.2-01 | rst_ni low resets the priority state immediately, without waiting for a clock edge. — STIMULUS: After reset, req_i = all ones, gnt_i=1 for 10 cycles so idx_o=10. Then set gnt_i=0 and drive rst_ni=0 midway between two rising edges of clk_i (clock keeps running or clock stopped for this phase), keep low 2 cycles, release rst_ni between edges. — EXPECTED: Before rst_ni falls idx_o=10; within the same clock period (before the next rising edge of clk_i) idx_o becomes 0 (the post-reset priority) and stays 0 while rst_ni=0; after release with req_i all ones and gnt_i=1, idx_o sequence restarts 0,1,2,... |
| CHK-010 | test | reset | Synchronous clear of priority state | RR-T1.4.3-01 | clr_i high clears the state at the next rising edge of clk_i only. — STIMULUS: After reset, req_i = all ones, gnt_i=1 for 20 cycles (idx_o=20). Set gnt_i=0, then raise clr_i=1 shortly after a rising edge, hold for exactly one rising edge, then clr_i=0. Repeat once with gnt_i=1 during the clear edge. — EXPECTED: idx_o stays 20 while clr_i=1 before the rising edge (no asynchronous effect); right after the rising edge with clr_i=1 idx_o=0. With gnt_i=1 at the clear edge, idx_o is also 0 after that edge (clear wins over advance); subsequent grants go 0,1,2,... |

## Not verified by simulation

| Rule | Reason | Note |
|---|---|---|
| RR-T1.2-02 | not_applicable_to_dut | ExtPrio=0 in this configuration; external priority via rr_i is not enabled. |
| RR-T1.2-04 | not_applicable_to_dut | FairArb=1 in this configuration; the FairArb=0 next-state method is not present. |
| RR-T1.3.3-01 | static_or_structural | Overriding data_t is a parameter/type choice at elaboration, not a simulation property. |
| RR-T1.3.4-02 | not_applicable_to_dut | Static priority via rr_i='0 only applies with ExtPrio=1; ExtPrio=0 here. |
| RR-T1.3.5-01 | not_applicable_to_dut | AxiVldRdy=0 here; also binds the upstream source, not the DUT. |
| RR-T1.3.5-02 | not_applicable_to_dut | AxiVldRdy=0 in this configuration. |
| RR-T1.3.6-01 | not_applicable_to_dut | LockIn=0 in this configuration. |
| RR-T1.3.8-01 | static_or_structural | Dependent parameter IdxWidth must not be overridden; elaboration/lint concern. |
| RR-T1.3.9-01 | static_or_structural | Dependent type idx_t must not be overridden; elaboration/lint concern. |

## Assumptions

- The priority state after reset and after clr_i is index 0 (the common reset value of the round-robin counter); the spec only says the state is reset/cleared.
- req_o is the OR of req_i, and gnt_o is gnt_i routed to the selected input idx_o only (one-hot or zero); the rules do not state this outright.
- The priority state advances only on a handshake (req_o=1 and gnt_i=1 at a rising edge); with gnt_i=0 idx_o is held while req_i is unchanged.
- Sources follow the non-AXI req/gnt rule (AxiVldRdy=0): once req_i[k] is raised it stays high until gnt_o[k]=1. Tests drive this as a stimulus constraint.
- The choice of input when the highest-priority input is idle is treated as unspecified ('random'), so the order checks start from the 2nd grant of a window.
