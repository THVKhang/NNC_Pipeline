# Verification contract (Gate 2)

```
interface: 9 ports, 1 parameters, clock clk_i, reset {'name': 'rst_ni', 'active_low': True}
checks: 10 {'assertion': 6, 'test': 4}  rules 9: in checks 8, not verified 1, uncovered 0 (after first pass 0), unknown IDs 0
calls: 1 (0 cached)  cost US$0.1213
```

> **UNREVIEWED:** built while G1_rules was not approved.

## Interface

| Port | Dir | Width | Type |
|---|---|---|---|
| clk_i | input | 1 | Clock |
| rst_ni | input | 1 | Reset (asynchronous, active low) |
| clr_i | input | 1 | Data |
| en_i | input | 1 | Data |
| delta_i | input | 4 | Data |
| bound_i | input | 4 | Data |
| q_o | output | 4 | Data |
| last_o | output | 1 | Data |
| trip_o | output | 1 | Data |

## Checks

| ID | Kind | Group | Title | Rules | Behavior / expected |
|---|---|---|---|---|---|
| CHK-001 | assertion | counter | last_o flags the last iteration | TC-T2-03 | At every rising edge of clk_i with rst_ni=1: last_o=1 if and only if q_o equals bound_i in that same cycle (combinational, no delay). |
| CHK-002 | assertion | counter | trip_o is en_i during the last iteration | TC-T2-04, TC-T1-01 | At every rising edge of clk_i with rst_ni=1: trip_o=1 if and only if en_i=1 and last_o=1 in that same cycle (no delay). |
| CHK-003 | assertion | counter | Counter resets to 0 after a trip | TC-T2-05, TC-T1-01 | If rst_ni=1, clr_i=0 and trip_o=1 at a rising edge of clk_i, then after that edge (sampled at the next rising edge) q_o=0. No external reset or clear is needed. |
| CHK-004 | assertion | counter | Step adds delta_i when not on the last iteration | TC-T2-02, TC-T2-01 | If rst_ni=1, clr_i=0, en_i=1 and last_o=0 at a rising edge of clk_i, then at the next rising edge q_o equals (the previous q_o + the previous delta_i) modulo 2^Width (Width=4). |
| CHK-005 | assertion | counter | Counter holds when en_i is low | TC-T2-02 | If rst_ni=1, clr_i=0 and en_i=0 at a rising edge of clk_i, then at the next rising edge q_o has the same value as before, and trip_o=0 in the cycle where en_i=0. |
| CHK-006 | assertion | reset | Reset starts the count at 0 | TC-T2-01 | While rst_ni=0, q_o=0 (asynchronous, checked at every rising edge of clk_i while rst_ni=0); at the first rising edge after rst_ni goes to 1, q_o=0. |
| CHK-007 | test | counter | Basic loop with en_i always high, several trips | TC-T1-01, TC-T2-01, TC-T2-02, TC-T2-03, TC-T2-04, TC-T2-05, TC-T3-01 | q_o follows j = 0, delta_i, 2*delta_i, ..., bound_i and then starts again at 0 without any reset; last_o and trip_o pulse on the last iteration. — STIMULUS: Reset with rst_ni=0 for 2 cycles, then rst_ni=1. Keep clr_i=0, delta_i=1, bound_i=3 constant. Drive en_i=1 for 12 cycles (3 full loops, like an outer i loop running the j loop 3 times). — EXPECTED: q_o sampled at each rising edge after reset is 0,1,2,3,0,1,2,3,0,1,2,3,0. last_o=1 exactly in the cycles where q_o=3, else 0. trip_o=1 exactly in the cycles where q_o=3 (en_i=1), so trip_o pulses every 4 cycles, 3 times in total. In the cycle after every trip q_o=0. q_o is never greater than bound_i. |
| CHK-008 | test | counter | Random en_i gaps step one iteration per en_i | TC-T2-02, TC-T2-03, TC-T2-04, TC-T2-05 | Each cycle with en_i=1 moves exactly one iteration; cycles with en_i=0 keep q_o; a trip happens only on en_i=1 during the last iteration. — STIMULUS: After reset, clr_i=0, delta_i=2, bound_i=6 constant. Drive en_i randomly (about 50% high) for 200 cycles, including at least one run of 3+ cycles with en_i=0 while q_o=6. — EXPECTED: A reference model (q=0; on en_i=1: q = (q==bound_i) ? 0 : q+delta_i) matches q_o every cycle. q_o only takes values 0,2,4,6. While q_o=6 and en_i=0, last_o=1 and trip_o=0 and q_o stays 6. trip_o=1 only in cycles with en_i=1 and q_o=6, and the number of trip_o pulses equals floor(number of en_i=1 cycles / 4). After each trip q_o=0 in the next cycle. |
| CHK-009 | test | counter | Loop tracking with delta_i=incr and bound_i=(N-1)*incr | TC-T3-03, TC-T3-01, TC-T2-01, TC-T1-01 | For each legal (incr, N) setting, the counter takes exactly N steps per loop and trips on the N-th step. — STIMULUS: In one simulation, for each setting (incr, N) in {(2,4)->bound_i=6, (3,5)->bound_i=12, (5,4)->bound_i=15, (1,16)->bound_i=15, (0,1)->bound_i=0, (4,1)->bound_i=0}: pulse rst_ni=0 for 1 cycle, set delta_i=incr and bound_i=(N-1)*incr, clr_i=0, then drive en_i=1 for 2*N cycles. — EXPECTED: For each setting q_o goes 0, incr, ..., (N-1)*incr, then 0 again, twice. last_o=1 only when q_o=(N-1)*incr. trip_o=1 exactly on the N-th and 2N-th en_i cycles (for N=1, on every en_i cycle with q_o staying 0). q_o never goes above bound_i. |
| CHK-010 | test | reset | Reset in the middle of a loop | TC-T2-01 | The count starts from 0 after reset, also when reset comes in the middle of a loop. — STIMULUS: delta_i=1, bound_i=7, clr_i=0, en_i=1. After 5 counted cycles (q_o=5) drive rst_ni=0 between clock edges for 2 cycles, then rst_ni=1 and en_i=1 for 9 more cycles. — EXPECTED: q_o=0 while rst_ni=0 (asynchronous). After release q_o goes 0,1,...,7,0; trip_o=1 only in the cycle with q_o=7 and en_i=1. |

## Not verified by simulation

| Rule | Reason | Note |
|---|---|---|
| TC-T3-02 | not_observable_at_interface | CounterExceedsBound is an internal simulation assertion of the RTL; whether it fires cannot be seen at the ports. Illegal setups (e.g. delta_i=2, bound_i=7) are not driven. Legal behavior q_o <= bound_i is checked in CHK-007 and CHK-009. |

## Assumptions

- Width=4 for the simulation, so q_o, delta_i and bound_i are 4 bits and sums are modulo 16.
- last_o and trip_o are combinational outputs in the same cycle as q_o/en_i (last iteration means q_o == bound_i).
- q_o is 0 after reset (the loop starts at j=0); rst_ni works asynchronously.
- clr_i has no rule; all checks use clr_i=0, and assertions use clr_i=0 as a condition.
- delta_i and bound_i stay constant during a loop (changed only during reset), as the T3 rules require.
