# Verification contract (Gate 2)

```
interface: 10 ports, 2 parameters, clock clk, reset {'name': 'resetn', 'active_low': True}
checks: 9 {'assertion': 2, 'test': 7}  rules 38: in checks 9, not verified 29, uncovered 0 (after first pass 0), unknown IDs 0
calls: 1 (0 cached)  cost US$0.2596
```

> **UNREVIEWED:** built while G1_rules was not approved.

## Interface

| Port | Dir | Width | Type |
|---|---|---|---|
| clk | input | 1 | Clock |
| resetn | input | 1 | Reset (synchronous, active low) |
| pcpi_valid | input | 1 | Data |
| pcpi_insn | input | 32 | Data |
| pcpi_rs1 | input | 32 | Data |
| pcpi_rs2 | input | 32 | Data |
| pcpi_wr | output | 1 | Data |
| pcpi_rd | output | 32 | Data |
| pcpi_wait | output | 1 | Data |
| pcpi_ready | output | 1 | Data |

## Checks

| ID | Kind | Group | Title | Rules | Behavior / expected |
|---|---|---|---|---|---|
| CHK-001 | assertion | pcpi | pcpi_wait held until pcpi_ready | PM-T1.1-09 | If resetn=1, pcpi_valid=1, pcpi_wait=1 and pcpi_ready=0 at a rising edge of clk, then at the next rising edge pcpi_wait=1 or pcpi_ready=1 (pcpi_wait never drops before pcpi_ready is asserted for the instruction in flight). Disabled while resetn=0. |
| CHK-002 | assertion | pcpi | Multiply completion always writes a result | PM-T1.1-05, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04 | At every rising edge of clk with resetn=1: pcpi_ready=1 implies pcpi_wr=1 in the same cycle, and pcpi_wr=1 implies pcpi_ready=1 in the same cycle. The DUT only completes MUL/MULH/MULHSU/MULHU, and all of them write rd. |
| CHK-003 | test | mul | MUL lower-XLEN product | RVM-T1.1-01, PM-T1.1-04, PM-T1.1-05 | MUL returns the lower 32 bits of rs1*rs2 on pcpi_rd, with pcpi_ready=1 and pcpi_wr=1. — STIMULUS: After reset (resetn=0 for at least 2 cycles, then 1), for each operand pair: drive pcpi_valid=1, pcpi_insn=MUL (opcode 0110011, funct7 0000001, funct3 000, random rd/rs1/rs2 fields), and pcpi_rs1/pcpi_rs2. Hold all of them stable until the edge where pcpi_ready=1 is sampled, then drive pcpi_valid=0 for at least 1 cycle. Operands: all pairs from {0, 1, 0xFFFFFFFF, 0x80000000, 0x7FFFFFFF, 0x00010000, 0xAAAAAAAA} plus at least 1000 random pairs. — EXPECTED: For each operation, pcpi_ready=1 together with pcpi_wr=1 within the timeout, and pcpi_rd = (rs1*rs2) mod 2^32 at that edge. Example: 0xFFFFFFFF*0xFFFFFFFF gives 0x00000001; 0x80000000*0xFFFFFFFF gives 0x80000000. |
| CHK-004 | test | mul | MULH signed x signed upper half | RVM-T1.1-02, PM-T1.1-04, PM-T1.1-05 | MULH returns bits [63:32] of the signed x signed 64-bit product. — STIMULUS: Same handshake as CHK-003 with pcpi_insn=MULH (funct3 001). Uses the same corner set plus at least 1000 random pairs. — EXPECTED: pcpi_ready=1 and pcpi_wr=1, with pcpi_rd = bits[63:32] of (signed(rs1)*signed(rs2)). Examples: 0xFFFFFFFF*0xFFFFFFFF gives 0x00000000; 0x80000000*0x80000000 gives 0x40000000; 0x80000000*0x00000001 gives 0xFFFFFFFF. |
| CHK-005 | test | mul | MULHU unsigned x unsigned upper half | RVM-T1.1-03, PM-T1.1-04, PM-T1.1-05 | MULHU returns bits [63:32] of the unsigned x unsigned product. — STIMULUS: Same handshake as CHK-003 with pcpi_insn=MULHU (funct3 011). Uses the same corner set plus at least 1000 random pairs. — EXPECTED: pcpi_ready=1 and pcpi_wr=1, with pcpi_rd = bits[63:32] of (unsigned(rs1)*unsigned(rs2)). Examples: 0xFFFFFFFF*0xFFFFFFFF gives 0xFFFFFFFE; 0x80000000*0x80000000 gives 0x40000000. |
| CHK-006 | test | mul | MULHSU signed x unsigned upper half | RVM-T1.1-04, PM-T1.1-04, PM-T1.1-05 | MULHSU returns bits [63:32] of signed rs1 times unsigned rs2. — STIMULUS: Same handshake as CHK-003 with pcpi_insn=MULHSU (funct3 010). Uses the same corner set plus at least 1000 random pairs. — EXPECTED: pcpi_ready=1 and pcpi_wr=1, with pcpi_rd = bits[63:32] of (signed(rs1)*unsigned(rs2)). Examples: rs1=0xFFFFFFFF, rs2=0xFFFFFFFF gives 0xFFFFFFFF; rs1=0x00000001, rs2=0xFFFFFFFF gives 0x00000000; rs1=0x80000000, rs2=0xFFFFFFFF gives 0x80000000. |
| CHK-007 | test | mul | Back-to-back MULH[SU|U] then MUL on same operands | RVM-T1.1-09, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04 | In the recommended high/low sequence, both results are correct whether or not the DUT fuses the operations. — STIMULUS: For 200 random operand pairs and corner pairs: issue MULH (or MULHU or MULHSU, chosen at random), then MUL with the same pcpi_rs1/pcpi_rs2 and the same rs1/rs2 fields, and rdh different from rs1 and rs2. Insert exactly 1 cycle of pcpi_valid=0 between them, following the CHK-003 handshake. Also run with 0 to 3 idle cycles and with interleaved operations on different operands. — EXPECTED: The first pcpi_ready/pcpi_wr returns the correct upper 32 bits and the second returns the lower 32 bits of the same product. No stale or mixed result appears when operands change between operations. |
| CHK-008 | test | pcpi | pcpi_wait handshake for multi-cycle multiply | PM-T1.1-08, PM-T1.1-09, PM-T1.1-04 | For each multiply, pcpi_wait is asserted early enough to stop the illegal-instruction timeout, and it stays high until pcpi_ready. — STIMULUS: Issue MUL, MULH, MULHSU and MULHU (10 random operand pairs each) with the CHK-003 handshake. Record the edge at which pcpi_valid first rises (cycle 0), the first edge with pcpi_wait=1, and the edge with pcpi_ready=1. — EXPECTED: For every operation where pcpi_ready is not already 1 within 2 cycles, pcpi_wait=1 is sampled at some edge no later than cycle 16. That edge is before or equal to the pcpi_ready edge, and pcpi_wait stays 1 at every edge from its first assertion until pcpi_ready=1. pcpi_ready=1 occurs exactly once per issued instruction. |
| CHK-009 | test | pcpi | Non-multiply instructions are not acknowledged | PM-T1.1-04, PM-T1.1-08 | The DUT decodes only MUL/MULH/MULHSU/MULHU. For any other instruction it leaves pcpi_wait, pcpi_ready and pcpi_wr low, so the host can raise an illegal instruction exception. — STIMULUS: Drive pcpi_valid=1 for 20 cycles each, with random pcpi_rs1/pcpi_rs2, using each of these pcpi_insn values: DIV/DIVU/REM/REMU (opcode 0110011, funct7 0000001, funct3 100..111); ADD (opcode 0110011, funct7 0000000, funct3 000); opcode 0110011, funct7 0100000; funct7 0000001 and funct3 000 with opcode 0010011 and with a custom-0 opcode 0001011; and random 32-bit words that are not MUL-type encodings. Put pcpi_valid=0 for 2 cycles between items. Finally, issue one legal MUL. — EXPECTED: pcpi_wait=0, pcpi_ready=0 and pcpi_wr=0 at every rising edge during each non-multiply item, which covers more than 16 cycles. The final MUL completes correctly, as in CHK-003. |

## Not verified by simulation

| Rule | Reason | Note |
|---|---|---|
| PM-T1.1.1.2-01 | not_applicable_to_dut | ENABLE_MUL is a parameter of the picorv32 top, not of this DUT. CHK-003 to CHK-006 verify the MUL[H[SU\|U]] functionality of this core. |
| PM-T1.1.1.2-02 | not_applicable_to_dut | ENABLE_PCPI and the gating of the external interface belong to the picorv32 CPU top. |
| PM-T1.1.1.3-01 | not_applicable_to_dut | Concerns ENABLE_FAST_MUL and picorv32_pcpi_fast_mul, which is a different core. |
| PM-T1.1.1.3-02 | static_or_structural | Choosing which core is instantiated in the CPU top is an elaboration/structure property. |
| PM-T1.1.1.3-03 | not_observable_at_interface | The 40/72 cycle counts are full-CPU instruction execution times. They include fetch/decode overhead that is not visible at this DUT's ports. CHK-008 records DUT latency only for information. |
| PM-T1.1-01 | not_applicable_to_dut | Binds the master (CPU). Used as the stimulus constraint in CHK-003 to CHK-009: pcpi_valid and pcpi_insn are driven together. |
| PM-T1.1-02 | not_applicable_to_dut | Binds the master. Used as a stimulus constraint: pcpi_rs1 and pcpi_rs2 stay valid and stable while pcpi_valid=1, until pcpi_ready. |
| PM-T1.1-06 | not_applicable_to_dut | Register-file writeback is done by the CPU. The DUT side (pcpi_rd and pcpi_wr) is checked in CHK-002 to CHK-006. |
| PM-T1.1-07 | not_applicable_to_dut | The illegal-instruction exception is raised by the CPU. The DUT's non-acknowledge of unsupported instructions is checked in CHK-009. |
| PM-T1.1-10 | covered_by_other_check | CPU-side behavior. The DUT obligation (pcpi_wait asserted within 16 cycles) is checked in CHK-008. |
| RVM-T1.1-05 | design_guideline | Software code-sequence advice. CHK-007 exercises the sequence. |
| RVM-T1.1-06 | design_guideline | Software advice. CHK-007 randomizes MULH, MULHU and MULHSU. |
| RVM-T1.1-07 | design_guideline | Software constraint. Applied as a stimulus constraint in CHK-007. |
| RVM-T1.1-08 | design_guideline | Software constraint. Applied as a stimulus constraint in CHK-007. |
| RVM-T1.1-10 | not_applicable_to_dut | mulw is RV64-only; this DUT is 32-bit. |
| RVM-T1.1-11 | not_applicable_to_dut | RV64 software rule. |
| RVM-T1.2-01 | not_applicable_to_dut | Division is implemented by picorv32_pcpi_div, not by this DUT. CHK-009 checks that DIV/DIVU are not acknowledged. |
| RVM-T1.2-02 | not_applicable_to_dut | Remainder is not implemented by this DUT. CHK-009 checks that REM/REMU are not acknowledged. |
| RVM-T1.2-03 | not_applicable_to_dut | Division feature is not present in this DUT. |
| RVM-T1.2-04 | not_applicable_to_dut | Division feature is not present in this DUT. |
| RVM-T1.2-05 | design_guideline | Software sequence advice, and division is not present in this DUT. |
| RVM-T1.2-06 | design_guideline | Software constraint for the division sequence. |
| RVM-T1.2-07 | not_applicable_to_dut | Division fusion; there is no divider in this DUT. |
| RVM-T1.2-08 | not_applicable_to_dut | RV64-only division instructions. |
| RVM-T1.2-09 | not_applicable_to_dut | RV64-only remainder instructions. |
| RVM-T1.2-10 | not_applicable_to_dut | Division by zero; there is no divider in this DUT. |
| RVM-T1.2-11 | not_applicable_to_dut | Signed division overflow; there is no divider in this DUT. |
| RVL-T1-01 | design_guideline | ISA opcode-allocation advice for extension designers. Nothing to observe in simulation. |
| RVL-T1-03 | design_guideline | ISA opcode-allocation advice for extension designers. Nothing to observe in simulation. |

## Assumptions

- The rules do not give the instruction encodings. They are taken from the standard RV32M listing: opcode 0110011 (OP), funct7 0000001, funct3 000=MUL, 001=MULH, 010=MULHSU, 011=MULHU, 100..111=DIV/DIVU/REM/REMU.
- XLEN=32 for this DUT, because pcpi_rs1, pcpi_rs2 and pcpi_rd are 32 bits wide.
- The testbench acts as the PCPI master (the PicoRV32 role). It holds pcpi_valid, pcpi_insn, pcpi_rs1 and pcpi_rs2 stable from assertion until pcpi_ready=1 is sampled, and then drops pcpi_valid for at least 1 cycle.
- The rules give no exact DUT latency, so each multiply uses a completion timeout of 1000 clk cycles.
- The rules give no reset values for the outputs, so no reset-value check is planned. The tests always start after holding resetn=0 for at least 2 cycles.
