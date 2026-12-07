# Blind run: c_rr_arb_tree (ROADMAP 35, 2026-12-07)

The flow on a medium module it was not written for: `cc_rr_arb_tree` of
[common_cells](https://github.com/pulp-platform/common_cells) (commit `e73baaec2c`, SHL-0.51), a logarithmic
round-robin arbitration tree with 64 inputs of 32-bit data by default, four one-bit options (`ExtPrio`,
`AxiVldRdy`, `LockIn`, `FairArb`) and the sub-module `cc_lzc`. The specification is the documentation a user of
the module has: its row in the README's module table and the documentation comments (`///`) of the file (sources
in `NOTICE.md`). Run with `nnc run` from `inbox/c_rr_arb_tree/`, unreviewed (gates bypassed, results marked
UNREVIEWED), Claude Code, default models, cost cap 30 USD. Nothing in `rtl/`, `verif/` or the records was edited
by hand.

## Every intervention

| Step | Intervention | By |
|---|---|---|
| Choice | The AXI modules of verilog-axi need Arm's AMBA specification as a standard; rules quoting it could not be committed. `cc_rr_arb_tree` has its behaviour in openly licensed comments. | Claude (delegated) |
| Inputs | README row and the `///` comments, each parameter and port comment under its declaration; RTL `cc_rr_arb_tree.sv`, `cc_lzc.sv`, `cc_pkg.sv` and the repository's `include/` under `rtl/include/` (`inbox.json`: top, tag `RR`, library `rtl/include`). | Claude (delegated) |
| Intake | Verdict *adapt* (no port table): `nnc adapt` wrote `spec/cc_rr_arb_tree_interface.md`. | code, no choice |
| Run 1 (1.58 USD) | Whole flow, default configuration only. Nothing to fix. | — |
| Bug benchmark | 6 hand-written faults (`bugs/bugs.json`), `nnc bench` (no agent). Two of them stop the simulation through an assertion of the RTL itself (`$stop`); the record showed the failed checker as "never hit" and the remaining tests as failed with no message. Fixed in `nnc/sim.py` (stop recorded, counters kept as a lower bound, tests named as not run to the end) and `nnc/report.py`; unit test. Bench run again. | Claude, fix of the flow |
| Sweep | `nnc params --sweep` proposed nothing: no legal values in the documentation, and the RTL's check `ASSERT_INIT(numin_0, NumIn, ..)` has no comparison. Fixed in `nnc/sweep.py`: a one-bit parameter (`parameter bit LockIn`) has the legal values 0 and 1 by its type, and a bare `NumIn` in an assertion means "not 0"; `--limit` added. Unit test. `nnc params c_rr_arb_tree --sweep --limit 6 --write`. | Claude, fix of the flow |
| Run 2 (1.56 USD) | `nnc run --from sim`: 7 configurations; 3 failures in other configurations, triaged by A9. | — |
| Report | A test that stopped on another check's monitor was still counted against its own checks, and with a run set the message prefix `[failed in ..]` hid the check it named; the report also said mutation used only the primary run when it used three. Fixed in `nnc/report.py`; unit tests. | Claude, fix of the flow |

## Outcome

- Default configuration: tests 7/7 pass, checks 10/10 PASS, line coverage 100 %, mutation 63.6 % (7/11). The four
  surviving mutants were all in `generate` branches the default (`NumIn` = 64, a power of two) never builds.
- Seven configurations (default, `NumIn` 1 and 129, each one-bit option flipped): checks 9/10 PASS; line 99.6 %,
  block 100 %, expression 95.5 %, toggle 97.2 %, functional 93.3 %; mutation 83.3 % (10/12), each mutant run in a
  configuration that executes its line.
- Failures only in other configurations (work/triage.md), left for the reviewer:
  - `AxiVldRdy` = 1: CHK-003 fails 151 times. With vld/rdy handshakes the RTL drives a `gnt_o` bit (a "ready")
    when no input requests; the contract's "otherwise gnt_o = 0" is not in the documentation. Triage C.
  - `LockIn` = 1: the test's own starvation counter starts one handshake earlier than the assertion of the same
    rule, which passes. Triage B (test).
  - `NumIn` = 1 and 129: the random regression asserts stimulus it cannot produce with one input (no contention)
    or with 129 (no idle cycle). Triage B (test).
- Open questions of the review (rules.md): what "a *random* other active input" means for a reference model, the
  reset value of the priority, `LockIn` with `AxiVldRdy`, whether `clr_i` releases a lock, and a measurable
  fairness bound.
- Bug benchmark (`work/bench.md`): 6/6 caught.
- Agent cost: 3.15 USD (1.58 + 1.56), under the cap of 30 USD.
