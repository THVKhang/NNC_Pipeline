# Sign-off packet — c_trip_counter

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 9 — FAILED 2, NOT_VERIFIED_BY_SIM 1, VERIFIED 6
- **Checks:** 10 — FAIL 1, PASS 9
- **Tests:** {'pass': 5}
- **Simulated configuration:** one (parameters {'Width': 4}, seed 1)
- **Code coverage:** line 74.2 %, block 81.8 %, expression 100.0 %, toggle 80.9 %, functional 83.3 %
- **Mutation score:** 100.0 % (4 of 4 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

Checks not passing: CHK-004. The triage agent read the specification, the RTL, the tests and the logs, and gives the most likely cause. It changes nothing; you decide.

### CHK-004 (assertion) 'Step adds delta_i when not on the last iteration' — 1 fail out of 584 hits, first and only fail at 3370000 ps = 3370 ns (sim.log:59, sim.l…

- **Most likely:** the test or checker is likely wrong
- **Specification:** Spec text only: "Set `delta_i` to `j_incr` and `bound_i` to `j_bound`, and `q_o` will track `j` in the following loop nest" (spec/c_trip_counter_Design_Specification.md:16) and "Step the `j` loop iterations by asserting `en_i` for each iteration." (spec/...Specification.md:22). Rules: TC-T2-02 statement "Each assertion of en_i must step the counter by one loop iteration, advancing q_o by delta_i" (rules.json:90-102); TC-T2-01 (rules.json:63-77). Contract CHK-004 behavior (contract.json:165): "I…
- **RTL:** cc_delta_counter.sv:55-67: counter_d = counter_q + delta_i when en_i=1 (load_i=0, down_i=0 are tied off at cc_trip_counter.sv:69-70). cc_delta_counter.sv:69: `FFARNC(counter_q, counter_d, clr_i, '0, clk_i, rst_ni)` has async reset and sync clear; clear is driven by clr_i || trip_o (cc_trip_counter.sv:67). q_o = counter_q[Width-1:0] (cc_delta_counter.sv:53), so the step is modulo 2^Width. last_o = (q_o == bound_i) and trip_o = last_o && en_i (cc_trip_counter.sv:77-78). On any edge with en_i=1, !…
- **Options:** Fix test (most likely needed): (1) In test_c_trip_counter.py, make each test leave the DUT idle at the end (drive en_i=0, for example one drv.cycle(0)) or assert rst_ni before changing delta_i/bound_i. Change configuration only while rst_ni=0, as contract.json:266 requires: assert rst_ni first, then write delta_i/bound_i/en_i, all at a falling edge. (2) Start the clock once, or make sure start_clock does not create an extra 0->1 edge at the start of each test, for example by checking the nnc_co…

## 5. What this verification does not cover

**1 requirement(s) cannot be checked by simulation** (static, structural, timing, process...). They need another method: lint, CDC, STA, synthesis, review. First ones:

- TC-T3-02 (): The CounterExceedsBound assertion must fire when the counter sequence, stepping by j_incr, does not land exactly on j_bound and exceeds it. — *not_observable_at_interface*

Outside this flow in every case: formal proof, CDC/RDC analysis, static timing, synthesis, DFT.

## 6. Weak spots of the verification itself

Mutation testing changed one RTL line at a time (4 faults). A fault no check notices is a gap, unless it changes nothing visible (an *equivalent* mutant, claimed below by an agent).


Code or cover points never reached (first ones):

- line cc_delta_counter.sv:23
- line cc_delta_counter.sv:24
- line cc_delta_counter.sv:26
- line cc_delta_counter.sv:28
- line cc_delta_counter.sv:58
- line cc_delta_counter.sv:59
- line cc_delta_counter.sv:62
- line cc_trip_counter.sv:53
- functional nnc_cov.sv:0 COVP-006
- functional nnc_cov.sv:0 COVP-007

## 7. Reproduce without NNC

`designs/c_trip_counter/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_trip_counter/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_trip_counter    # same outcome as the recorded results?
```

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The test/checker issue behind “CHK-004 (assertion) 'Step adds delta_i when not on the last iteration' — 1 fail out of 58…” is fixed and the run repeated.
- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] The unreached code and cover points are unreachable by design or accepted.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_trip_counter G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
