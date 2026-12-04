# Sign-off packet — c_pcpi_mul

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 38 — FAILED 9, NOT_VERIFIED_BY_SIM 29
- **Checks:** 9 — FAIL 8, PASS 1
- **Tests:** {'fail': 7, 'pass': 10}
- **Simulated configuration:** one (parameters {'STEPS_AT_ONCE': 1, 'CARRY_CHAIN': 4}, seed 1)
- **Code coverage:** line 96.5 %, block 96.0 %, expression 100.0 %, toggle 100.0 %, functional 100.0 %
- **Mutation score:** 91.7 % (11 of 12 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

Checks not passing: CHK-001, CHK-003, CHK-004, CHK-005, CHK-006, CHK-007, CHK-008, CHK-009. The triage agent read the specification, the RTL, the tests and the logs, and gives the most likely cause. It changes nothing; you decide.

### test_cov_101_mul_hold_ready: CHK-001 monitor error at edge 79 (pcpi_wait=1,pcpi_ready=0 with pcpi_valid=1 at edge 78, then pcpi_wait=0,pcpi_ready=0 at edge 79)

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77: "A PCPI core that needs more than a couple of cycles to execute an instruction, should assert `pcpi_wait` as soon as the instruction has been decoded successfully and keep it asserted until it asserts `pcpi_ready`." (rule PM-T1.1-09, rules.json:346-369, strength SHOULD). The spec does not say when pcpi_wait must drop after pcpi_ready, or how long pcpi_valid must stay low between instructions. This was raised as an open question in rules.json:1079-1089 (…
- **RTL:** rtl/picorv32.v:2221-2238: pcpi_wait comes from a 2-flop pipeline. instr_* <= decode(pcpi_valid & insn) at each edge (2227-2234), then pcpi_wait <= instr_any_mul (2236). Nothing clears pcpi_wait on mul_finish or pcpi_ready. So pcpi_wait follows pcpi_valid two edges late. With the hold-through-ready driver, the MUL ready (produced at edge R, line 2310-2313) is sampled at R+1 with valid=1. valid is 0 only at R+2 (gap(1)), and the next MUL is valid from R+3. Then instr_mul is 1 after R+1, 0 after R…
- **Options:** Designer decision needed on PM-T1.1-09 timing. (1) Clarify the spec (preferred first step): state (a) how many edges after pcpi_ready pcpi_wait may stay high, and (b) the minimum pcpi_valid-low gap between instructions. Then align contract.json CHK-001/CHK-003/CHK-007. (2) If the spec says wait must fall with or by ready, or must never be 1 for an undecoded instruction, fix the RTL. For example, clear pcpi_wait when mul_finish or pcpi_ready, or register it as instr_any_mul && pcpi_valid (picorv…

### test_cov_102_mulh_corners: CHK-001 monitor errors at edges 72, 142, 212

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** Same as for test_cov_101: c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09, SHOULD keep pcpi_wait asserted until pcpi_ready). Nothing is said about when wait drops after ready or about the minimum valid-low gap. Open questions at rules.json:1079-1089 are unanswered. CHK-004 stimulus is "Same handshake as CHK-003" (contract.json:185), with a valid-low time of at least 1 cycle (contract.json:171).
- **RTL:** picorv32.v:2227-2236: pcpi_wait lags pcpi_valid by 2 edges and is not cleared by ready (2307-2315). For MULH the counter starts at 63-STEPS_AT_ONCE (2291), giving 64 steps. One MULH plus 1 hold edge plus 1 gap edge is 70 edges, which matches the failing edges 72, 142 and 212 (period 70). At each boundary, the next MULH's first valid edge sees the previous MULH's leftover wait=1 with ready=0, and the next edge has wait=0. All 4 MULH results are correct, since the asserts at line 237 did not fail.
- **Options:** Same decision as test_cov_101. Clarify the spec on wait deassertion and valid gap. If wait must not linger, fix the RTL: clear or gate pcpi_wait with pcpi_valid or mul_finish at picorv32.v:2236, keeping mul_start (2219) at one pulse per instruction. If the lag is legal, make CHK-001 apply to the instruction in flight in both test_c_pcpi_mul_cov1.py:61-74 and nnc_chk_pcpi.sv:24, without weakening the hold-until-ready requirement. Or require a valid-low gap of 2 or more edges in the contract and …

### test_cov_103_mulhsu_corners: CHK-001 monitor errors at edges 72 and 142

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09). Timing of wait after ready and the valid gap are not specified (rules.json:1079-1089 unanswered). CHK-006 uses the CHK-003 handshake (contract.json:213, 171).
- **RTL:** Same mechanism (picorv32.v:2227-2238, 2307-2315). MULHSU takes 64 steps (2291), so the period is 70 edges. Leftover pcpi_wait=1 from the finished MULHSU is visible on the first valid edge of the next MULHSU and drops at the following edge. That happens at 2 boundaries, edges 72 and 142. The results are correct.
- **Options:** Same as test_cov_101: clarify the spec; fix the RTL (clear or gate pcpi_wait); or make CHK-001 identity-aware in both the cocotb monitor and the SVA, or set a minimum gap of 2 edges. Do not drop the check.

### test_cov_104_mulhu_corners: CHK-001 monitor error at edge 72

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09). Wait deassertion and valid gap are unspecified (rules.json:1079-1089). CHK-005 uses the CHK-003 handshake (contract.json:199, 171).
- **RTL:** Same mechanism (picorv32.v:2236 lags valid by 2 edges and is not cleared by ready at 2310). The first MULHU finishes. After the hold edge and one gap edge, the second MULHU is valid while the leftover wait=1 is shown, and wait drops at edge 72. Both results are correct (asserts at lines 264 and 267 passed).
- **Options:** Same as test_cov_101: spec clarification, an RTL change to pcpi_wait generation, or an identity-aware CHK-001 (monitor and SVA) or a minimum gap of 2 edges. No weakening.

### test_cov_105_high_low_pairs: CHK-001 monitor errors at edges 72, 181, 290

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09). CHK-007 stimulus (contract.json:229): "Insert exactly 1 cycle of pcpi_valid=0 between them, following the CHK-003 handshake." Wait deassertion timing is unspecified (rules.json:1079-1089).
- **RTL:** Same mechanism. After each MULH/MULHSU/MULHU (70 edges including hold), gap(1) is followed by MUL. The MUL's first valid edge sees the leftover wait=1 from the high-part op, and wait drops at the next edge: edge 72, then +109 (70+38+1 extra idle from gap(2)) = 181, then 290. The MUL→next-high boundary uses gap(2) (line 290) and does not fail. All 6 results are correct.
- **Options:** Same as test_cov_101. Note that the 1-cycle gap here is required by CHK-007 (contract.json:229), so changing the gap needs a contract or spec change. Other options: an RTL change to pcpi_wait (picorv32.v:2236) or an identity-aware CHK-001 in both the monitor and the SVA.

### test_cov_106_high_then_mul_new_operands: CHK-001 monitor error at edge 72

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09). CHK-007 (contract.json:229) includes interleaved operations on different operands with the CHK-003 handshake. Wait deassertion is unspecified (rules.json:1079-1089).
- **RTL:** MULH completes (70 edges). After gap(1), the MUL with new operands is valid at an edge where the leftover pcpi_wait=1 (picorv32.v:2236) is still shown. Wait drops at edge 72 and rises again at the following edge. The MUL result is correct and not stale (assert at line 305 passed).
- **Options:** Same as test_cov_101: clarify the spec; fix the RTL pcpi_wait generation; or make CHK-001 identity-aware (monitor and SVA) or set a minimum gap. No weakening.

### test_cov_108_non_mul_after_mul: CHK-001 monitor error at edge 40

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77 (PM-T1.1-09). CHK-009 (contract.json:255-257): for non-multiply instructions the DUT leaves pcpi_wait, pcpi_ready and pcpi_wr low. Valid gap and wait deassertion are unspecified (rules.json:1079-1089).
- **RTL:** MUL finishes. The hold edge, then gap(1), then DIV is presented with valid=1. On DIV's first valid edge, the leftover pcpi_wait=1 from the MUL (picorv32.v:2236, from instr_mul decoded during the hold edge) is visible with ready=0, so the CHK-001 antecedent holds. At edge 40, wait=0 because the DIV is not decoded (2227-2234), so CHK-001 fires. present_non_mul (test lines 171-176) samples from the first edge after DIV is driven and sees 0/0/0, so CHK-009 itself passed. Here the leftover wait clea…
- **Options:** Same as test_cov_101. In addition, the designer should decide whether a leftover pcpi_wait=1 during an unsupported instruction's first edge is acceptable for PM-T1.1-07/08. If not, fix the RTL so pcpi_wait is gated by current pcpi_valid or cleared on finish (picorv32.v:2236), and consider extending CHK-009 to sample from the first valid edge. If it is acceptable, make CHK-001 identity-aware in both the monitor and the SVA.

### Assertion CHK-001 (nnc_chk_pcpi.sv a_CHK_001): 4828 fails / 404548 hits, first fail at 460000 ps

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** c_pcpi_mul_Design_Specification.md:74-77: "should assert pcpi_wait as soon as the instruction has been decoded successfully and keep it asserted until it asserts pcpi_ready" (PM-T1.1-09, SHOULD). contract.json:140 formalises it as an assertion. The timing of pcpi_wait deassertion after ready and the valid-low gap are not specified (rules.json:1079-1089, unanswered).
- **RTL:** picorv32.v:2221-2238: pcpi_wait <= instr_any_mul, and instr_* <= decode(pcpi_valid). This is a 2-edge lag, with no clear on mul_finish or ready (2307-2315). In the base tests the driver drops valid as soon as ready is seen (test_c_pcpi_mul.py:163-166) and then gap(1) (line 253, 80% of the time). So valid is low for exactly one edge, and the next instruction's first valid edge sees the leftover wait=1 and ready=0. Wait goes to 0 at the next edge. The SVA fires once per such boundary. The fail sp…
- **Options:** (1) Clarify the spec and contract: the allowed pcpi_wait deassertion latency after pcpi_ready, and the minimum pcpi_valid-low gap between instructions. (2) If wait must not carry into the next instruction, fix the RTL at picorv32.v:2236 (for example, clear on mul_finish or pcpi_ready, or gate with pcpi_valid), keep mul_start one-shot per instruction, and re-run all tests. (3) If the 2-edge lag is legal, make CHK-001 precise rather than weaker: arm it only for the instruction whose valid has bee…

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

## 7. Reproduce without NNC

`designs/c_pcpi_mul/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_pcpi_mul/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_pcpi_mul    # same outcome as the recorded results?
```

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The specification question behind “test_cov_101_mul_hold_ready: CHK-001 monitor error at edge 79 (pcpi_wait=1,pcpi_ready=0 w…” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_102_mulh_corners: CHK-001 monitor errors at edges 72, 142, 212” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_103_mulhsu_corners: CHK-001 monitor errors at edges 72 and 142” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_104_mulhu_corners: CHK-001 monitor error at edge 72” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_105_high_low_pairs: CHK-001 monitor errors at edges 72, 181, 290” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_106_high_then_mul_new_operands: CHK-001 monitor error at edge 72” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “test_cov_108_non_mul_after_mul: CHK-001 monitor error at edge 40” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The specification question behind “Assertion CHK-001 (nnc_chk_pcpi.sv a_CHK_001): 4828 fails / 404548 hits, first fail at 46…” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] Each surviving mutant is either truly equivalent or a known gap I accept.
- [ ] The unreached code and cover points are unreachable by design or accepted.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_pcpi_mul G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
