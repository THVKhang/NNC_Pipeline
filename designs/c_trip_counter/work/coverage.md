# Coverage closure

Metric **line**, target None %, status **not_requested**.

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 23/31 | 74.2 % |
| block | 9/11 | 81.8 % |
| expression | 5/5 | 100.0 % |
| toggle | 76/94 | 80.9 % |
| functional | 25/30 | 83.3 % |

### Functional cover points never hit

- COVP-006: Clear while counter is non-zero
- COVP-007: Clear together with en_i in a non-last iteration
- COVP-008: Clear together with trip
- COVP-009: q_o is 0 after a clear
- COVP-019: Cross incr=2 x N=8

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| block | cc_delta_counter.sv | 2 | 58, 61 |
| line | cc_delta_counter.sv | 7 | 23, 24, 26, 28, 58, 59, 62 |
| line | cc_trip_counter.sv | 1 | 53 |
| toggle | cc_delta_counter.sv | 16 | 23, 24, 26, 28, 30 |
| toggle | cc_trip_counter.sv | 2 | 53 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 74.2 % (23/31) | | | |
