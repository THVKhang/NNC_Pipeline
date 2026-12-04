# Sign-off packet — c_lzc

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 5 — FAILED 4, NOT_VERIFIED_BY_SIM 1
- **Checks:** 5 — FAIL 1, PASS 4
- **Tests:** {'fail': 2}
- **Simulated configurations:** 3 runs in 3 configurations (base, Width_1, Width_5); see `run_set.json` and the *Run set* table of the report
- **Code coverage:** line 100.0 %, block 100.0 %, expression 88.1 %, toggle 56.6 %, functional 100.0 %
- **Mutation score:** 83.3 % (5 of 6 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

Checks not passing: CHK-005. The triage agent read the specification, the RTL, the tests and the logs, and gives the most likely cause. It changes nothing; you decide.

## 5. What this verification does not cover

**1 requirement(s) cannot be checked by simulation** (static, structural, timing, process...). They need another method: lint, CDC, STA, synthesis, review. First ones:

- LZ-T1.1-01 (): cnt_o must equal the number of trailing zeros of in_i counted from the LSB. — *not_applicable_to_dut*

Outside this flow in every case: formal proof, CDC/RDC analysis, static timing, synthesis, DFT.

## 6. Weak spots of the verification itself

Mutation testing changed one RTL line at a time (6 faults; each in the run that executes its line, a survivor again in every other configuration). A fault no check notices is a gap, unless it changes nothing visible (an *equivalent* mutant, claimed below by an agent).

- M02 `cc_lzc.sv:102` zero_to_one (survived in base.s1, Width_1.s1, Width_5.s1): **gap** — 

## 7. Reproduce without NNC

`designs/c_lzc/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_lzc/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_lzc    # same outcome as the recorded results?
```

The kit reproduces the primary run base.s1; the other runs differ only by the settings in `run_set.json`.

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The failing checks are analysed (`nnc triage`).
- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] Each surviving mutant is either truly equivalent or a known gap I accept.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_lzc G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
