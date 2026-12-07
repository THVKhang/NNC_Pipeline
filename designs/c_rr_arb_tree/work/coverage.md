# Coverage closure

Metric **line**, target None %, status **not_requested**.

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 264/265 | 99.6 % |
| block | 35/35 | 100.0 % |
| expression | 5649/5918 | 95.5 % |
| toggle | 10643/10944 | 97.2 % |
| functional | 28/30 | 93.3 % |

Design scope: left out: never-executed points of package code that the elaborated design does not contain (Verilator instruments every function of an imported package, called or not), and toggles of signal bits that Yosys constant propagation proves constant with the run's parameters, except on signals where the simulator recorded a toggle of such a bit (then the signal counts whole). Left out:
- block: 161 points (over all points 35/196, 17.9 %)
- line: 273 points (over all points 264/538, 49.1 %)
- toggle: 8 points (over all points 10643/10952, 97.2 %)

### Functional cover points never hit

- COVP-015: Only extreme inputs 0 and 63 request
- COVP-026: All-ones data forwarded

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| expression | cc_lzc.sv | 185 | 94, 95, 102, 103 |
| expression | cc_rr_arb_tree.sv | 32 | 116, 237, 238, 276 |
| line | cc_rr_arb_tree.sv | 1 | 110 |
| toggle | cc_lzc.sv | 42 | 49 |
| toggle | cc_rr_arb_tree.sv | 259 | 110, 126, 127, 174, 221 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 100.0 % (47/47) | | | |
| final | 99.6 % (264/265) | | | measured again |
