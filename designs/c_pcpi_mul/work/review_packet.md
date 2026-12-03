# Sign-off packet — c_pcpi_mul

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 38 — FAILED 1, NOT_VERIFIED_BY_SIM 29, VERIFIED 8
- **Checks:** 9 — FAIL 1, PASS 8
- **Tests:** {'pass': 8}
- **Simulated configuration:** one (parameters {'STEPS_AT_ONCE': 1, 'CARRY_CHAIN': 4}, seed 1)
- **Code coverage:** line 96.5 %, block 96.0 %, expression 100.0 %, toggle 100.0 %, functional 16.1 %
- **Mutation score:** 91.7 % (11 of 12 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

Checks not passing: CHK-001. The triage agent read the specification, the RTL, the tests and the logs, and gives the most likely cause. It changes nothing; you decide.

### CHK-001 'pcpi_wait held until pcpi_ready' — 4816 fails / 403232 hits, first fail at 460000 (460 ns). All 8 cocotb tests pass (results.json:17-57), including CH…

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** spec/c_pcpi_mul_Design_Specification.md:74-77: "A PCPI core that needs more than a couple of cycles to execute an instruction, should assert `pcpi_wait` as soon as the instruction has been decoded successfully and keep it asserted until it asserts `pcpi_ready`." This becomes rule PM-T1.1-09 (rules.json:346-369, strength SHOULD, condition "PCPI core has asserted pcpi_wait"). The spec does not say when pcpi_wait must drop after pcpi_ready, and it does not set a minimum pcpi_valid=0 gap between in…
- **RTL:** rtl/picorv32.v:2221-2238: instr_mul* are re-decoded on every clock from pcpi_valid/pcpi_insn (2227-2234), and `pcpi_wait <= instr_any_mul;` (2236). So pcpi_wait is pcpi_valid&&is_mul delayed by 2 registers and does not depend on pcpi_ready. pcpi_ready is a 1-cycle pulse registered from mul_finish (2307-2314). Failing sequence with a 1-cycle gap: edge N produces ready=1 (wait=1). The TB drops valid, so edge N+1 samples valid=0. instr is still 1 from edge N, so wait stays 1 after N+1, and ready r…
- **Options:** 1) Clarify the spec (recommended first step): answer the open questions in rules.json:1079 and 1088. Either (a) state that pcpi_wait may stay high for up to 1 cycle after pcpi_ready, so the minimum pcpi_valid=0 gap between PCPI instructions is 2 cycles (matching the real PicoRV32 host), or (b) state that pcpi_wait must be 0 in the cycle after pcpi_ready and that back-to-back issue with a 1-cycle gap is legal. Record the answer in contract.json decisions/assumptions (line 410). 2) If (a): fix th…

## 5. What this verification does not cover

**29 requirement(s) cannot be checked by simulation** (static, structural, timing, process...). They need another method: lint, CDC, STA, synthesis, review. First ones:

- PM-T1.1.1.2-01 (): Setting ENABLE_MUL internally enables PCPI and instantiates the picorv32_pcpi_mul core implementing the MUL[H[SU|U]] instructions. — *not_applicable_to_dut*
- PM-T1.1.1.2-02 (): The external PCPI interface must not be functional unless ENABLE_PCPI is also set, even when ENABLE_MUL or ENABLE_FAST_MUL internally enables PCPI. — *not_applicable_to_dut*
- PM-T1.1.1.3-01 (): Setting ENABLE_FAST_MUL internally enables PCPI and instantiates the picorv32_pcpi_fast_mul core implementing the MUL[H[SU|U]] instructions. — *not_applicable_to_dut*
- PM-T1.1.1.3-02 (): When both ENABLE_MUL and ENABLE_FAST_MUL are set, ENABLE_MUL is ignored and the fast multiplier core is instantiated. — *static_or_structural*
- PM-T1.1.1.3-03 (): With ENABLE_MUL, a MUL instruction executes in 40 cycles and a MULH[SU|U] instruction executes in 72 cycles. — *not_observable_at_interface*
- PM-T1.1-01 (): The PicoRV32 core asserts pcpi_valid and outputs the instruction word on pcpi_insn when an unsupported instruction is encountered with PCPI activated. — *not_applicable_to_dut*
- PM-T1.1-02 (): The PicoRV32 core decodes the rs1 and rs2 fields and outputs the values of those registers on pcpi_rs1 and pcpi_rs2 while pcpi_valid is asserted. — *not_applicable_to_dut*
- PM-T1.1-06 (): The PicoRV32 core decodes the rd field of the instruction and writes the value from pcpi_rd to that register. — *not_applicable_to_dut*
- PM-T1.1-07 (): If no PCPI core acknowledges the instruction within 16 clock cycles of pcpi_valid, the core raises an illegal instruction exception and calls the interrupt han… — *not_applicable_to_dut*
- PM-T1.1-10 (): The PicoRV32 core must not raise an illegal instruction exception for an instruction while pcpi_wait is asserted by a PCPI core. — *covered_by_other_check*
- RVM-T1.1-05 (): Software should use the sequence mulh rdh,rs1,rs2 followed by mul rdl,rs1,rs2. — *design_guideline*
- RVM-T1.1-06 (): mulhu or mulhsu may be used instead of mulh in the recommended high/low multiply sequence when appropriate. — *design_guideline*
- RVM-T1.1-07 (): The source register specifiers rs1 and rs2 must appear in the same order in both instructions of the high/low multiply sequence. — *design_guideline*
- RVM-T1.1-08 (): In the high/low multiply sequence, rdh must not be the same register as rs1 or rs2. — *design_guideline*
- RVM-T1.1-10 (): mulw multiplies the lower 32 bits of the source registers and writes the sign extension of the lower 32 bits of the result to the destination register. — *not_applicable_to_dut*
- … 14 more in work/rtm.json

Outside this flow in every case: formal proof, CDC/RDC analysis, static timing, synthesis, DFT.

## 6. Weak spots of the verification itself

Mutation testing changed one RTL line at a time (12 faults). A fault no check notices is a gap, unless it changes nothing visible (an *equivalent* mutant, claimed below by an agent).

- M05 `picorv32.v:2257` eq_to_ne: claimed equivalent: With the default CARRY_CHAIN=4, the mutant uses the full carry-save branch instead of the 4-bit carry-chain branch. Both branches keep rd+rdx equal to the same running sum. In both, every pending car…

1 requirement(s) below the mutation threshold of 85.0 %: RVM-T1.1-04

Code or cover points never reached (first ones):

- line picorv32.v:2258
- line picorv32.v:2259
- line picorv32.v:2260
- functional nnc_cov.sv:0 COVP-001
- functional nnc_cov.sv:0 COVP-002
- functional nnc_cov.sv:0 COVP-003
- functional nnc_cov.sv:0 COVP-004
- functional nnc_cov.sv:0 COVP-010
- functional nnc_cov.sv:0 COVP-011
- functional nnc_cov.sv:0 COVP-012

## 7. Reproduce without NNC

`designs/c_pcpi_mul/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_pcpi_mul/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_pcpi_mul    # same outcome as the recorded results?
```

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The specification question behind “CHK-001 'pcpi_wait held until pcpi_ready' — 4816 fails / 403232 hits, first fail at 46000…” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] Each surviving mutant is either truly equivalent or a known gap I accept.
- [ ] The unreached code and cover points are unreachable by design or accepted.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_pcpi_mul G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
