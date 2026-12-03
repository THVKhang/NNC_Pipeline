# Coverage closure

Metric **line**, target None %, status **not_requested**.

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 14/14 | 100.0 % |
| block | 2/2 | 100.0 % |
| expression | 7/9 | 77.8 % |
| toggle | 17/24 | 70.8 % |
| functional | 18/18 | 100.0 % |

Design scope: left out: never-executed points of package code that the elaborated design does not contain (Verilator instruments every function of an imported package, called or not), and toggles of signal bits that Yosys constant propagation proves constant with the run's parameters, except on signals where the simulator recorded a toggle of such a bit (then the signal counts whole). Left out:
- block: 23 points (over all points 2/25, 8.0 %)
- line: 39 points (over all points 14/53, 26.4 %)

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| expression | cc_lzc.sv | 2 | 102, 103 |
| toggle | cc_lzc.sv | 7 | 48, 49, 50 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 100.0 % (14/14) | | | |
