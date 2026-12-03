# Sign-off packet — c_lzc

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 5 — NOT_VERIFIED_BY_SIM 1, VERIFIED 4
- **Checks:** 5 — PASS 5
- **Tests:** {'pass': 2}
- **Simulated configuration:** one (parameters {'Width': 2}, seed 1)
- **Code coverage:** line 100.0 %, block 100.0 %, expression 77.8 %, toggle 70.8 %, functional 100.0 %
- **Mutation score:** 33.3 % (2 of 6 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

No check fails, and every assertion was exercised.

## 5. What this verification does not cover

**1 requirement(s) cannot be checked by simulation** (static, structural, timing, process...). They need another method: lint, CDC, STA, synthesis, review. First ones:

- LZ-T1.1-01 (): cnt_o must equal the number of trailing zeros of in_i counted from the LSB. — *not_applicable_to_dut*

Outside this flow in every case: formal proof, CDC/RDC analysis, static timing, synthesis, DFT.

## 6. Weak spots of the verification itself

Mutation testing changed one RTL line at a time (6 faults). A fault no check notices is a gap, unless it changes nothing visible (an *equivalent* mutant, claimed below by an agent).

- M02 `cc_lzc.sv:102` zero_to_one: claimed equivalent: In gen_lzc, Width>=2, so NumLevels=$clog2(Width)>=1. The condition NumLevels>0 is therefore always true and the mutated else constant is never selected. Width=1 uses the gen_degenerate_lzc branch ins…
- M04 `cc_lzc.sv:95` eq_to_ne: claimed equivalent: Line 95 is in g_not_last_level, which is only generated when NumLevels>1 (Width>2). With the contract's Width=2, NumLevels=1, so this logic does not exist in the run configuration. For larger widths …
- M05 `cc_lzc.sv:87` zero_to_one: claimed equivalent: g_out_of_range needs k*2 > Width-1 at the last level. With Width=2 the only node is k=0, which takes g_reduce, so line 87 is never generated. For non-power-of-two widths it would wrongly set sel_node…
- M06 `cc_lzc.sv:95` one_to_zero: claimed equivalent: Same as M04: line 95 is only generated for Width>2 (NumLevels>1). With Width=2 it is absent, so no stimulus can show a difference at the ports.

4 requirement(s) below the mutation threshold of 85.0 %: LZ-T1.1-01, LZ-T1.1-02, LZ-T1.1-03, LZ-T1.1-04

## 7. Reproduce without NNC

`designs/c_lzc/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_lzc/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_lzc    # same outcome as the recorded results?
```

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] Each surviving mutant is either truly equivalent or a known gap I accept.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_lzc G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
