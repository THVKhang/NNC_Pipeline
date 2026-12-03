# Blind run: c_trip_counter (ROADMAP 30, 2026-12-03)

The flow on a module it was not written for: `cc_trip_counter` of
[common_cells](https://github.com/pulp-platform/common_cells) (commit `e73baaec2c`, SHL-0.51), a counter that
returns to 0 when it reaches a bound. The specification is the documentation a user of the module has: its row in
the README's module table and the description comment at the head of the file (sources in `NOTICE.md`). Run with
`nnc run` from `inbox/c_trip_counter/`, unreviewed (gates bypassed, results marked UNREVIEWED), Claude Code,
default models, cost cap 5 USD. Nothing in `rtl/`, `verif/` or the records was edited by hand.

## Every intervention

| Step | Intervention | By |
|---|---|---|
| Inputs | README row and the description comment; RTL `cc_trip_counter.sv`, `cc_delta_counter.sv` and the repository's `include/` under `rtl/include/` (`inbox.json`: top, tag `TC`, library `rtl/include`). The first preparation gave only two headers; `registers.svh` includes `deprecated/registers.svh`, so the whole `include/` folder was given. | Claude (delegated) |
| Intake | Verdict *adapt* (no port table): `nnc adapt` wrote `spec/cc_trip_counter_interface.md`. | code, no choice |
| Run 1 (1.29 USD) | Whole flow. CDC failed: Yosys stopped on an internal assertion with `hierarchy -chparam Width 4` (the top passes `Width` to a parameterised child). Fixed in `nnc/cdc.py`, `nnc/sim.py` and `nnc/unr.py`: `chparam -set` before `hierarchy`. `nnc run --from cdc` (no agent): no crossing, clean. | Claude, fix of the flow |
| Records | `work/adapt.md` named the library files by their absolute path on this machine. Fixed in `nnc/adapt.py` (paths relative to the design); `nnc adapt c_trip_counter` rewrote the record (the interface document did not change). | Claude, fix of the flow |

## Outcome

- Tests 5/5 pass; checks 9/10 PASS; rules 6 verified, 2 failed, 1 not verified by simulation; mutation 100 % (4/4).
- One assertion failure (CHK-004, 1 of 584 hits) at the boundary between two tests. Triage: B (test): the
  previous test leaves `en_i` = 1 while the next one changes `delta_i` and `bound_i`. Left for the reviewer (no
  repair by A17 in this run).
- Coverage: line 74.2 %, block 81.8 %, expression 100 %, toggle 80.9 %, functional 83.3 %. `clr_i` is never
  driven to 1: the specification does not mention it, so the contract states "clr_i has no rule; all checks use
  clr_i=0".
- Bug benchmark (`work/bench.md`): 2/3 caught. Not caught: `clr_i` ignored, for the reason above. The flow does not
  invent behaviour the documentation does not give.
- Agent cost: 1.29 USD.
