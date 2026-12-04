# Coverage closure

Metric **functional**, target 90.0 %, status **target_met**.

Failures of the baseline that triage judged not a fault of the verification, left open for a person; they did not stop the closure (a new failure would have): test_cov_101_mul_hold_ready (C_spec_unclear), test_cov_102_mulh_corners (C_spec_unclear), test_cov_103_mulhsu_corners (C_spec_unclear), test_cov_104_mulhu_corners (C_spec_unclear), test_cov_105_high_low_pairs (C_spec_unclear), test_cov_106_high_then_mul_new_operands (C_spec_unclear), test_cov_108_non_mul_after_mul (C_spec_unclear), CHK-001 (C_spec_unclear).

## Measured baseline (the designer chooses whether to set a target, and on which metric)

| Metric | Covered | Percent |
|---|---|---|
| line | 82/85 | 96.5 % |
| block | 24/25 | 96.0 % |
| expression | 33/33 | 100.0 % |
| toggle | 1290/1290 | 100.0 % |
| functional | 31/31 | 100.0 % |

Design scope: left out: never-executed points of package code that the elaborated design does not contain (Verilator instruments every function of an imported package, called or not), and toggles of signal bits that Yosys constant propagation proves constant with the run's parameters, except on signals where the simulator recorded a toggle of such a bit (then the signal counts whole). Left out:
- toggle: 296 points (over all points 1290/1586, 81.3 %)

### Uncovered code items (simulator coverage; read with the RTL)

| Metric | File | Points | Lines |
|---|---|---|---|
| block | picorv32.v | 1 | 2257 |
| line | picorv32.v | 3 | 2258, 2259, 2260 |

## Closure

| Round | Coverage | Scenarios | Tests added | Note |
|---|---|---|---|---|
| baseline | 16.1 % (5/31) | | | |
| 1 | 100.0 % (31/31) | 9 | test_cov_101_mul_hold_ready, test_cov_102_mulh_corners, test_cov_103_mulhsu_corners, test_cov_104_mulhu_corners, test_cov_105_high_low_pairs, test_cov_106_high_then_mul_new_operands, test_cov_107_start_after_long_idle, test_cov_108_non_mul_after_mul, test_cov_109_reset_abort_recovery | functional failure: verification finding, see triage |
