# Coverage closure

Metric **line**, target None %, status **not_requested**.

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 82/85 | 96.5 % |
| block | 24/25 | 96.0 % |
| expression | 33/33 | 100.0 % |
| toggle | 1290/1290 | 100.0 % |
| functional | 5/31 | 16.1 % |

Design scope: left out: never-executed points of package code that the elaborated design does not contain (Verilator instruments every function of an imported package, called or not), and toggles of signal bits that Yosys constant propagation proves constant with the run's parameters, except on signals where the simulator recorded a toggle of such a bit (then the signal counts whole). Left out:
- toggle: 296 points (over all points 1290/1586, 81.3 %)

### Functional cover points never hit

- COVP-001: MUL completed
- COVP-002: MULH completed
- COVP-003: MULHSU completed
- COVP-004: MULHU completed
- COVP-010: pcpi_wait held up to completion
- COVP-011: Multi-cycle multiply (latency >= 8 cycles)
- COVP-012: Zero operand on completion
- COVP-013: MULH most-negative squared
- COVP-014: MULH mixed signs
- COVP-015: MULH both negative
- COVP-016: MULHSU negative rs1 with large unsigned rs2
- COVP-017: MULHSU positive rs1 with large unsigned rs2
- COVP-018: MULHU all-ones operands
- COVP-019: MUL with both operands negative
- COVP-020: MUL with overflowing product
- COVP-021: Upper-half result all ones
- COVP-022: Upper-half result zero with non-zero operands
- COVP-023: Fusable sequence MULH then MUL
- COVP-024: Fusable sequence MULHSU then MUL
- COVP-025: Fusable sequence MULHU then MUL
- COVP-026: High-half then MUL on different operands
- COVP-027: Back-to-back multiply start
- COVP-028: Multiply start after long idle
- COVP-029: Non-multiply right after a multiply completion
- COVP-030: First multiply after reset completes
- COVP-031: Recovery after reset during an in-flight multiply

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| block | picorv32.v | 1 | 2257 |
| line | picorv32.v | 3 | 2258, 2259, 2260 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 96.5 % (82/85) | | | |
