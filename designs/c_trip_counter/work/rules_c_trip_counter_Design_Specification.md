# Extracted rules - c_trip_counter_Design_Specification.md

```
rules: 9  by strength {'MUST': 8, 'SHOULD': 1}  by check {'both': 4, 'scenario': 4, 'assertion': 1}
normative sentences: 1  cited 0  skipped 1  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 3 (0 from cache)  cost US$0.0494  tokens in 9958 out 2097
```


## T1 cc_trip_counter

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| TC-T1-01 | MUST | system | both | The cc_trip_counter must automatically reset its count when it reaches the specified bound (trips), without needing an external reset. *(when: when the counter value reaches the specified bound)* | T1:s1, T1.1:s1 (p5) |

## T2 Example use case

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| TC-T2-01 | MUST | slave | scenario | q_o must track the inner loop variable j, starting at 0 and incrementing by delta_i each step up to bound_i. *(when: delta_i is set to j_incr and bound_i is set to j_bound)* | T2:s1, T2:s2 (p16) |
| TC-T2-02 | MUST | slave | scenario | Each assertion of en_i must step the counter by one loop iteration, advancing q_o by delta_i. *(when: en_i is asserted)* | T2:s3 (p22) |
| TC-T2-03 | MUST | slave | both | last_o must be asserted when the counter reaches the last iteration of the loop bounded by bound_i. *(when: counter has reached the last iteration of the loop)* | T2:s4 (p22) |
| TC-T2-04 | MUST | slave | assertion | trip_o must be asserted when en_i steps the loop during the last iteration, i.e. while last_o is asserted. *(when: en_i is asserted during the last iteration)* | T2:s5 (p22) |
| TC-T2-05 | MUST | slave | both | After stepping during the last iteration, the counter must reset so that q_o returns to its initial value of 0. *(when: after the loop is stepped during the last iteration (trip_o asserted))* | T2:s5 (p22) |

## T3 Caveats

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| TC-T3-01 | MUST | source | scenario | The bound input j_bound must be chosen so the counter, stepping by j_incr, lands exactly on j_bound on the last iteration. | T3:s1, T3:s3, T3:s4 (p31) |
| TC-T3-02 | MUST | system | both | The CounterExceedsBound assertion must fire when the counter sequence, stepping by j_incr, does not land exactly on j_bound and exceeds it. *(when: when the counter would step past j_bound without landing exactly on it)* | T3:s4 (p31) |
| TC-T3-03 | SHOULD | source | scenario | To track a loop with increment incr and N iterations, delta_i should be set to incr and bound_i to (N-1)*incr. *(when: when tracking a loop induction variable with increment incr and N iterations)* | T3:s5 (p39) |
