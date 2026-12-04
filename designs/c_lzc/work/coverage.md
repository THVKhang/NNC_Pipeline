# Coverage closure

Metric **line**, target None %, status **not_requested**.

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 35/35 | 100.0 % |
| block | 4/4 | 100.0 % |
| expression | 37/42 | 88.1 % |
| toggle | 86/152 | 56.6 % |
| functional | 18/18 | 100.0 % |

Design scope: left out: never-executed points of package code that the elaborated design does not contain (Verilator instruments every function of an imported package, called or not), and toggles of signal bits that Yosys constant propagation proves constant with the run's parameters, except on signals where the simulator recorded a toggle of such a bit (then the signal counts whole). Left out:
- block: 69 points (over all points 4/73, 5.5 %)
- line: 117 points (over all points 35/152, 23.0 %)

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| expression | cc_lzc.sv | 5 | 94, 102, 103 |
| toggle | cc_lzc.sv | 66 | 48, 49, 50 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 100.0 % (14/14) | | | |
| final | 100.0 % (35/35) | | | measured again |
