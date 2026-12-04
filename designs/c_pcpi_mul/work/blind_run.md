# Blind run: c_pcpi_mul (ROADMAP 30, 2026-12-03)

The flow on a module it was not written for: `picorv32_pcpi_mul` of [picorv32](https://github.com/YosysHQ/picorv32)
(commit `ef203c2b0a`, ISC), the multiplier co-processor of the M extension. The specification is the
documentation a user of this core has: the PCPI and MUL parts of the README, and the RISC-V standard it implements
(the M extension chapter and the RV32M encodings, CC-BY-4.0; the same files as `designs/c_pcpi_div`). Run with
`nnc run` from `inbox/c_pcpi_mul/`, unreviewed (gates bypassed, results marked UNREVIEWED), Claude Code, default
models, cost cap 12 USD. Nothing in `rtl/`, `verif/` or the records was edited by hand.

## Every intervention

| Step | Intervention | By |
|---|---|---|
| Inputs | README excerpt (lines in `NOTICE.md`), two standards; RTL `picorv32.v` unchanged (`inbox.json`: top, tag `PM`, standard tags `RVM`, `RVL`). | Claude (delegated) |
| Intake | Verdict *adapt* (no port table): `nnc adapt` wrote `spec/picorv32_pcpi_mul_interface.md`. | code, no choice |
| Run 1 (2.28 USD) | Whole flow, one run, no fault of the flow. | the flow |

## Outcome

- Tests 8/8 pass; checks 8/9 PASS; rules 8 verified, 1 failed, 29 not verified by simulation (the CPU side of PCPI,
  RV64, software guidelines); line coverage 96.5 %, block 96 %, expression and toggle 100 %; mutation 91.7 % (11/12).
- One assertion failure (CHK-001, "pcpi_wait held until pcpi_ready", 4816 of 403232 hits). Triage: C (the
  specification is unclear): the README does not say when `pcpi_wait` falls after `pcpi_ready`, nor the shortest
  gap between two instructions. The RTL keeps `pcpi_wait` one cycle longer; with a one-cycle gap the next
  instruction sees the old `pcpi_wait`. The review had already raised both as open questions. Left open for the
  designer.
- Functional coverage 16.1 % (5/31): most cover points of the plan were not reached; no coverage target was set.
- Bug benchmark (`work/bench.md`): 4/4 hand-written faults caught (MULH returning the low half, MULHU decoded as
  signed, one multiply step short, start without edge detection).
- Agent cost: 2.28 USD.

## Phase 33: functional coverage closure (2026-12-04, agents A10, A11, A9)

`nnc cover c_pcpi_mul --metric functional --target 90 --rounds 2 --unreviewed --max-cost 4`, then triage of the
new failures (`nnc flow --from triage --to triage --max-cost 2.3`).

| Step | What happened | By |
|---|---|---|
| Diagnosis before the run | 22 of the 26 missed cover points need a completed multiply, `done = pcpi_valid && pcpi_ready` at a rising edge. The test helper drops `pcpi_valid` at the falling edge where it sees `pcpi_ready`, so at every rising edge with `pcpi_ready` = 1, `pcpi_valid` was already 0: the plan's points could not count a single completion. The rest need a completion before them. Two pieces of the verification disagreed on when a handshake is sampled; neither saw the other. | Claude, reading the verification |
| Flow fault 9 | The closure agents (A10, A11) saw the cover points' titles and conditions in words, not the cover module, and were not told that a point is sampled at the rising edge. With the helper above they would have rewritten the same stimulus. A10 and A11 now get `verif/sva/nnc_cov.sv` (verification code, not RTL) and the sampling rule; A11 gets the points each scenario aims at. | Claude, fix of the flow |
| Flow fault 10 | Closure refused to start while any failure was in the baseline, so the open question of CHK-001 (triage C, left to the designer) blocked it for ever. Now a failure triage judged not a fault of the verification is listed and does not block; a failure judged B, or not triaged, still does, and any new failure still stops the loop. | Claude, fix of the flow |
| Round 1 | 9 scenarios, 9 new tests in `verif/tests/test_c_pcpi_mul_cov1.py` (A11 wrote its own driver that keeps `pcpi_valid` through the rising edge where `pcpi_ready` is 1). Functional coverage 16.1 % -> 100 % (31/31). 7 of the 9 tests fail. US$1.68. | A10, A11 |
| Triage of the 7 | All C (the specification is unclear), the same finding as CHK-001: `pcpi_wait` stays 1 one edge after `pcpi_ready`, and a next instruction issued after a one-cycle gap sees it, then it drops without `pcpi_ready`. The new tests check CHK-001 in their own monitor, so they fail where the SVA does. The README says neither when `pcpi_wait` falls nor the shortest gap. Left to the designer. US$1.03. | A9 |
| Report | The 7 tests name the check they were written for (CHK-003 to CHK-009) as their oracle, so those checks show FAIL; the failing line in each is the CHK-001 monitor, not the result value. Mutation unchanged, 91.7 % (11/12). Kit comparison SAME. | the flow |

Agent cost of the phase: US$2.71 (cap 4); the design's total is US$4.98.
