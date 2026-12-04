# Blind run: c_lzc (ROADMAP 30, 2026-12-03)

The flow on a module it was not written for: `cc_lzc` of
[common_cells](https://github.com/pulp-platform/common_cells) (commit `e73baaec2c`, SHL-0.51), a leading/trailing
zero counter. The specification is the documentation a user of the module has: its row in the README's module
table and the documentation comments (`///`) of the file (sources in `NOTICE.md`). Run with `nnc run` from
`inbox/c_lzc/`, unreviewed (gates bypassed, results marked UNREVIEWED), Claude Code, default models, cost cap
5 USD. Nothing in `rtl/`, `verif/` or the records was edited by hand.

## Every intervention

| Step | Intervention | By |
|---|---|---|
| Inputs | README row and the `///` comments of `cc_lzc.sv`; RTL `cc_lzc.sv`, `cc_pkg.sv` and the `include/` folder of the repository under `rtl/include/` (`inbox.json`: top, tag `LZ`, library `rtl/include`). | Claude (delegated) |
| Intake | Verdict *adapt* (no port table): `nnc adapt` wrote `spec/cc_lzc_interface.md`. | code, no choice |
| Flow fault 1 | The first check of the inputs stopped at *needs_input*: `adapt` copied the headers flat into `rtl/`, so `` `include "common_cells/assertions.svh" `` no longer resolved. Fixed in `nnc/adapt.py` (headers keep their folder). | Claude, fix of the flow |
| Run 1 (0.57 USD) | Agents through `gen-tests` fine; simulation did not build: the RTL's headers were never sent to the simulator host (only the files of the filelist). Fixed in `nnc/sim.py` (`rtl_headers`, also for mutation, CDC, formal and the kits). | Claude, fix of the flow |
| Run 2 (0.49 USD, from `sim`) | 0/2 tests pass. Triage: both B (test). The specification gives no default for `MODE`; the contract assumed trailing ("as in the common_cells lzc"), the RTL default is leading. The interface document said only "`Mode` (an enum) keeps the default of the RTL", without the value. | the flow |
| Flow fault 3 | `nnc adapt` now names an enum parameter's default (`Mode` = `LZC_LEADING_ZERO_CNT`, read from the `typedef enum` of the RTL) in a "Fixed parameter" table; the contract reads it into `fixed_parameters`, and the contract and test writers are told. `nnc adapt c_lzc` rewrote the interface document. | Claude, fix of the flow |
| Run 3 (0.39 USD) | The prose sentence alone changed nothing: the contract agent sees the interface tables, not the prose (cached answers reused). | the flow |
| Run 4 (0.34 USD) | With the table: 2/2 tests, 5/5 checks PASS. | the flow |

## Outcome (run 4)

- Tests 2/2 pass; checks 5/5 PASS; rules 4 verified, 1 not verified by simulation; line and block coverage 100 %,
  expression 77.8 %, toggle 70.8 %, functional 100 % (18/18).
- Mutation 33.3 % (2/6): the 4 survivors are on lines of the `generate` branches for wider inputs. Only `Width = 2`
  was simulated: the specification gives no legal widths, and the flow simulates the configuration it is given.
- Bug benchmark (`work/bench.md`): 3/3 hand-written faults caught (no reversal in leading mode, empty flag
  polarity, AND instead of OR in the tree).
- Open question raised by review (left open): the width of `cnt_o` and its value for `Width = 1`.
- Agent cost: 1.79 USD in all (4 runs).

## Phase 32: other widths (2026-12-04, no agent)

`nnc params c_lzc --sweep --write` proposed `run_set.json`: `Width` = 1 (the smallest value the RTL's own check
`` `ASSERT_INIT(width_0, Width > 0, ..) `` allows), 2 (the default) and 5 (2 x 2 + 1: an odd leaf in the tree of
`generate` levels). The specification gives no legal widths; the values come from the RTL, and the note of each
configuration says so. Then `nnc flow c_lzc --from sim --unreviewed --backend replay` (no agent; triage and the
attribution of mutants to rules, which need one, are recorded as not run).

| Step | What happened | By |
|---|---|---|
| Flow fault 7 | The test bench top kept the port widths of the interface document (`in_i` 2 bits): at `Width = 5` the tests drove a 2-bit port. The run set now reads the port widths of each configuration from the elaborated DUT (Verilator `--json-only`) and builds that configuration's test bench, interface file and kit folder with them (`integration.port_widths` in `results.json`). | Claude, fix of the flow |
| Flow fault 8 | The checkers (`nnc_chk_lzc.sv`, `nnc_cov.sv`) were written for the widths of the contract (`in_i != 2'b00`, `[1:0] in_i`): at other widths they compare truncated values and fail. Their results in those configurations are now not counted, and reported (`fixed_width_checks`): the assertions are evidence only at `Width = 2`; the tests, which read the width, run everywhere. The same rule applies to the mutants and to the kit comparison. | Claude, fix of the flow |
| Result | Tests: pass at 2 and 5, both fail at 1: in_i = 0 gives `cnt_o` = 1, the documentation says "the maximum number of zeros - 1", which is 0 for one bit. The RTL's `gen_degenerate_lzc` branch sets `cnt_o[0] = !in_i[0]`. This is the case the review had raised as an open question ("its value for `Width = 1`"). Not analysed by an agent (triage needs one); left for the reviewer: an RTL fault at `Width = 1`, or a width the documentation does not mean. | the flow |
| Mutation | Same six mutants as before: 83.3 % (5/6), was 33.3 %. The three survivors on the tree lines are killed at `Width = 5`; the one left changes the value of `cnt_o` for `NumLevels = 0`, which this branch (`Width > 1`) never has: an equivalent mutant. | the flow |
