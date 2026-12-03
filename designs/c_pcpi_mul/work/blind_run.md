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
