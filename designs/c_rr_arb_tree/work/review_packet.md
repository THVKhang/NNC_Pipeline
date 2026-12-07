# Sign-off packet — c_rr_arb_tree

This packet is for the person who decides gate **G4 (sign-off)**: *is this design verified well enough against its specification to release?* It collects only the items that need a human judgement. Everything else is in `work/report.md` (all checks and rules) and `work/triage.md`.

> **Not ready:** gates G1_rules, G2_contract, G3_verif_sources were bypassed. Approve them first.

## 1. Summary

- **Requirements (rules):** 20 — FAILED 2, NOT_VERIFIED_BY_SIM 9, VERIFIED 9
- **Checks:** 10 — FAIL 1, PASS 9
- **Tests:** {'fail': 2, 'pass': 5}
- **Simulated configurations:** 7 runs in 7 configurations (base, NumIn_1, NumIn_129, ExtPrio_1, AxiVldRdy_1, LockIn_1, FairArb_0); see `run_set.json` and the *Run set* table of the report
- **Code coverage:** line 99.6 %, block 100.0 %, expression 95.5 %, toggle 97.2 %, functional 93.3 %
- **Mutation score:** 83.3 % (10 of 12 injected faults detected)

## 2. Decisions taken for you

Every earlier gate was approved by a named person.

## 3. Failures and what they mean

Checks not passing: CHK-003. The triage agent read the specification, the RTL, the tests and the logs, and gives the most likely cause. It changes nothing; you decide.

### test_chk_008_rr_ignored [LockIn_1.s1]: CHK-004: input 4 still not granted after 64 handshakes (assert 64 < 64), raised from Sources.after_edge (test_c_rr_arb_t…

- **Most likely:** the test or checker is likely wrong
- **Specification:** Spec, c_rr_arb_tree_Design_Specification.md:9: "The cc_rr_arb_tree employs non-starving round robin-arbitration". Spec lines 75-78 (LockIn): "the index of the first request that wins the arbitration will be locked in case the destination is not able to grant the request in the same cycle." The spec gives no number for the starvation bound and does not say whether requests that arrive during a lock count in the next-state calculation. The 64-handshake bound comes from contract.json:208 (CHK-004)…
- **RTL:** cc_rr_arb_tree.sv:150-151: lock_d = req_o & ~gnt_i; req_d = lock_q ? req_q : req_i. While a decision is locked, the arbiter and the FairArb next-state logic see the frozen req_q (line 166), not live req_i. Lines 176-205: upper_mask/lower_mask are built from req_d, and rr_d = next_idx only on gnt_i && req_o. So when the stalled decision finally completes (lock_q=1, gnt_i=1), next_idx comes from the old mask. A request that rose during the stall (here, input 4) is not seen. Example: locked index …
- **Options:** Fix the test (preferred if the SVA reading is the intended one): in Sources, start counting handshakes from the edge after the request is first driven. For example, set age to None or -1 in _start() and enable it after the first after_edge, or skip incrementing in the cycle the request was created. That gives the same 'counted from that point' semantics as nnc_chk_arb.sv:59-69 while keeping the 64 bound. Do not loosen the bound. Clarify the spec/contract: state whether the rise edge counts as h…

### test_regression_random failed in NumIn_1.s1 and NumIn_129.s1. The reported message 'CHK-004: contention exercised, got 0 multi-request cycles' is the NumIn_1 f…

- **Most likely:** the test or checker is likely wrong
- **Specification:** Spec, c_rr_arb_tree_Design_Specification.md (module code doc) and RTL cc_rr_arb_tree.sv:113-118 define a pass-through for NumIn==1. The spec and contract define no requirement for 'number of multi-request cycles' or 'number of idle cycles'. These are testbench stimulus-quality goals, not DUT behaviour. contract.json:107-110 lists NumIn legal values as 'Not given'. CHK-004 (contract.json:208) and CHK-001 (contract.json:170) describe DUT properties only.
- **RTL:** NumIn=1: cc_rr_arb_tree.sv:114-118 gen_pass_through gives req_o=req_i[0], gnt_o[0]=gnt_i&(AxiVldRdy|req_i[0]), idx_o=0. With one input, req_i can never have more than one bit set. NumIn=129: the RTL arbitrates normally. Every functional check in the Python test (CHK-001/002/003 and the reference model) passed; only the end-of-test stimulus counters failed. The SVA NNC_FAIL CHK-002/003 lines in NumIn_129.s1.log come from the checker being written for fixed 64-bit ports and are marked not_verifia…
- **Options:** Fix the test: make the stimulus-coverage goals depend on the configuration. For N==1, mark the contention goal not_verifiable (as already done for CHK-006 at test:401-403) instead of asserting n_multi>100. For large N, add a deliberate drain phase (p_new=0, p_again=0, gnt_i=1 until all pending requests are granted) so idle cycles are produced, or force an idle window in each phase. Keep the thresholds for configurations where they are achievable. Clarify the spec/contract: state the legal NumIn…

### CHK-003 (gnt_o is one-hot at idx_o only on downstream grant): 151 fails, all in AxiVldRdy_1.s1 (results.json:206-233). The first fail is at 35895000 ps = 35895…

- **Most likely:** the specification is unclear or contradicts itself
- **Specification:** Spec, c_rr_arb_tree_Design_Specification.md:66-68: "If AxiVldRdy is set, the req/gnt signals are compliant with the AXI style vld/rdy handshake. Namely, upstream vld (req) must not depend on rdy (gnt), as it can be deasserted again even though vld is asserted." Spec lines 121-123 only say gnt_o means 'Input request is granted.' The contract behaviour 'otherwise gnt_o == 0' (contract.json:195) is not quoted from the spec. contract.json:339 lists it as an assumption: "gnt_o is gnt_i routed to the…
- **RTL:** cc_rr_arb_tree.sv:237-238: gnt_o[l*2] = gnt_nodes[Idx0] & (AxiVldRdy | req_d[l*2]) & ~sel, and gnt_o[l*2+1] = gnt_nodes[Idx0] & (AxiVldRdy | req_d[l*2+1]) & sel. Tree routing (lines 259, 266-267) sends gnt_i down to one leaf even when no input requests. With AxiVldRdy=1, the req_d term is forced to 1. So when gnt_i=1 and req_i==0 (req_o=0), exactly one gnt_o bit, the AXI 'ready' of the selected leaf, is driven to 1. This breaks the 'otherwise gnt_o == 0' branch of the SVA. This is the intended …
- **Options:** Clarify the spec/contract: state what gnt_o does when AxiVldRdy=1 and req_o=0. The likely intent is that gnt_o behaves as a ready signal and may be one-hot toward the arbitration winner even with no request. Update contract.json CHK-003 (line 195) and the assumption at line 339 to match. Then fix the checker so it implements the clarified rule rather than skipping it. With AxiVldRdy=1, keep the handshake branch (req_o&&gnt_i -> one-hot at idx_o). Replace 'gnt_o==0 otherwise' with the clarified …

## 5. What this verification does not cover

**9 requirement(s) cannot be checked by simulation** (static, structural, timing, process...). They need another method: lint, CDC, STA, synthesis, review. First ones:

- RR-T1.2-02 (): When ExtPrio is 1'b1, the highest-priority index must come from rr_i instead of the internal round-robin counter. — *not_applicable_to_dut*
- RR-T1.2-04 (): When FairArb is 1'b0, the next priority state must be the current state advanced by one. — *not_applicable_to_dut*
- RR-T1.3.3-01 (): The payload type data_t may be overwritten with a custom type. — *static_or_structural*
- RR-T1.3.4-02 (): For static priority arbitration, rr_i may be tied to '0. — *not_applicable_to_dut*
- RR-T1.3.5-01 (): When AxiVldRdy is 1'b1, the upstream req_i (vld) must not depend on gnt_o (rdy). — *not_applicable_to_dut*
- RR-T1.3.5-02 (): When AxiVldRdy is 1'b1, gnt_o may deassert again while the corresponding req_i is still asserted. — *not_applicable_to_dut*
- RR-T1.3.6-01 (): When LockIn is 1'b1, the arbiter must keep idx_o locked to the winning request until gnt_i grants it. — *not_applicable_to_dut*
- RR-T1.3.8-01 (): The dependent parameter IdxWidth must not be overwritten. — *static_or_structural*
- RR-T1.3.9-01 (): The dependent type idx_t must not be overwritten. — *static_or_structural*

Outside this flow in every case: formal proof, CDC/RDC analysis, static timing, synthesis, DFT.

## 6. Weak spots of the verification itself

Mutation testing changed one RTL line at a time (12 faults; each in the run that executes its line, a survivor again in every other configuration). A fault no check notices is a gap, unless it changes nothing visible (an *equivalent* mutant, claimed below by an agent).

- M04 `cc_rr_arb_tree.sv:182` zero_to_one (survived in base.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1): claimed equivalent: lower_idx only matters when upper_empty=1 and a handshake happens (gnt_i && req_o). Then no req_d bit above rr_q is set, and req_o=1 means some req_d bit at or below rr_q is set. The mutant only forc…
- M10 `cc_lzc.sv:102` zero_to_one (survived in base.s1, NumIn_129.s1, AxiVldRdy_1.s1, LockIn_1.s1): claimed equivalent: Inside gen_lzc, Width>=2, so NumLevels=$clog2(Width)>=1 and the condition NumLevels>0 is always true. The mutated else-branch constant can never be selected (the arbiter only instantiates cc_lzc for …

Code or cover points never reached (first ones):

- line cc_rr_arb_tree.sv:110
- functional nnc_cov.sv:0 COVP-015
- functional nnc_cov.sv:0 COVP-026

## 7. Reproduce without NNC

`designs/c_rr_arb_tree/sim/` holds a Makefile that runs the same regression with Verilator and cocotb only (Linux or WSL):

```bash
cd designs/c_rr_arb_tree/sim
make regression SEED=1 2>&1 | tee sim.log
cd ../../.. && python -m nnc kit-check c_rr_arb_tree    # same outcome as the recorded results?
```

The kit reproduces the primary run base.s1; the other runs differ only by the settings in `run_set.json`.

## 8. Checklist before signing

Answer every item. Sign only if each one is true, or record why not in the approval note:

- [ ] The test/checker issue behind “test_chk_008_rr_ignored [LockIn_1.s1]: CHK-004: input 4 still not granted after 64 handsh…” is fixed and the run repeated.
- [ ] The test/checker issue behind “test_regression_random failed in NumIn_1.s1 and NumIn_129.s1. The reported message 'CHK-0…” is fixed and the run repeated.
- [ ] The specification question behind “CHK-003 (gnt_o is one-hot at idx_o only on downstream grant): 151 fails, all in AxiVldRdy…” is decided by the specification owner, and the spec, contract or checker is updated.
- [ ] The requirements that simulation cannot check are assigned to another verification method.
- [ ] Each surviving mutant is either truly equivalent or a known gap I accept.
- [ ] The unreached code and cover points are unreachable by design or accepted.
- [ ] I reproduced the regression (or CI did) and the outcome matches the report.

Then: `nnc gate approve c_rr_arb_tree G4_signoff --by "<your name>" --note "<waivers, open items>"`. The approval is bound to the current results.json: a later run makes it STALE.
