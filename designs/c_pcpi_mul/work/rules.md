# Rules for review (Gate 1)

```
rules in 42: kept 38 (fixed 2), merged 0, rejected 4, unreviewed 0; open questions 7 (raised 7, answered from the documents 0, duplicates 0)
calls: 4 (0 from cache)  cost US$0.1713
```

Approve with `nnc gate approve <design> G1_rules --by <name>` after reading this sheet.

## Open questions (the designer decides: `nnc answer <design> <n> "<decision>" --by <name>`)

1. From which cycle are the 16 clock cycles counted (first cycle pcpi_valid is high?), and does 'acknowledges' mean asserting pcpi_wait or pcpi_ready within that window? (PM-T1.1-07, PM-T1.1-10) — *The spec only says 'within 16 clock cycles' (T1.1:s7). It does not say which cycle starts the count, for example the first cycle pcpi_valid is high. T1.1:s8-s9 say that asserting pcpi_wait prevents the illegal instruction exception, which suggests that either pcpi_wait or pcpi_ready counts as acknowledging, but 'acknowledges' is never formally defined. The designer must define the start cycle and the exact acknowledge condition.*
   - **Decision:** none yet
2. Must pcpi_insn, pcpi_rs1 and pcpi_rs2 stay stable for the whole time pcpi_valid is high, and when does pcpi_valid deassert relative to pcpi_ready? (PM-T1.1-01, PM-T1.1-02, PM-T1.1-04) — *The spec does not say whether pcpi_insn, pcpi_rs1 and pcpi_rs2 must stay stable while pcpi_valid is high. It also does not say when pcpi_valid deasserts relative to pcpi_ready. The designer must define this handshake timing.*
   - **Decision:** none yet
3. Is pcpi_wr only sampled in the cycle where pcpi_ready is high, and must pcpi_wait be deasserted in the same cycle as pcpi_ready or one cycle later? (PM-T1.1-05, PM-T1.1-06, PM-T1.1-09) — *The spec only says that pcpi_wr is asserted together with the result (T1.1:s5) and that pcpi_wait is kept asserted 'until it asserts pcpi_ready' (T1.1:s8). It does not say whether pcpi_wr is sampled only in the pcpi_ready cycle. It also does not say whether pcpi_wait must drop in the same cycle as pcpi_ready or one cycle later. The designer must define both.*
   - **Decision:** none yet
4. What is the expected MUL/MULH latency when ENABLE_FAST_MUL is used? The spec only gives cycle counts for ENABLE_MUL. (PM-T1.1.1.3-01, PM-T1.1.1.3-03) — *Cycle counts are given only for ENABLE_MUL: 40 cycles for MUL and 72 cycles for MULH[SU|U]. For picorv32_pcpi_fast_mul the spec only says it uses a single-cycle multiplier and gives no instruction latency. The designer must specify the latency for ENABLE_FAST_MUL.*
   - **Decision:** none yet
5. The spec only puts the register constraints (same rs1/rs2 order, rdh/rdq not equal to rs1/rs2) on software. If the core fuses these sequences, must its fusion logic check these conditions and fall back to two separate operations when they fail? If so, should verification test that results stay correct when rdh or rdq aliases a source register? (RVM-T1.1-07, RVM-T1.1-08, RVM-T1.1-09, RVM-T1.2-06, RVM-T1.2-07) — *The register constraints are written only as conditions on the recommended software sequence. The spec does not say whether the hardware must check them before fusing or fall back to two separate operations. It also does not say whether verification must test that results stay correct when rdh or rdq aliases a source register. The designer must decide.*
   - **Decision:** none yet
6. For the mul sequence, the spec requires rs1 and rs2 to be in the same order in both instructions. For the div/rem sequence, it only says rdq must differ from rs1 and rs2. Does the div/rem fusion also require identical rs1/rs2 order? It should, since division is not commutative. Should this be added as an explicit rule? (RVM-T1.2-05, RVM-T1.2-06, RVM-T1.2-07) — *For div/rem, the spec only says that rdq cannot be the same as rs1 or rs2. It does not state the same-order rs1/rs2 requirement that it gives for mul. Whether the div/rem fusion also requires the same operand order, and whether to add this as an explicit rule, is not stated in the documents.*
   - **Decision:** none yet
7. Is the core expected to implement mul/mulh or div/rem fusion at all? If it is not, the MAY fusion rules should be marked not applicable, not left as open scenarios. (RVM-T1.1-09, RVM-T1.2-07) — *The spec only says that microarchitectures 'can' fuse these sequences, so fusion is optional. The PCPI mul/div core descriptions never say whether this core fuses them. The designer must state whether fusion is implemented, or mark the fusion rules as not applicable.*
   - **Decision:** none yet


## c_pcpi_mul_Design_Specification.md

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| PM-T1.1.1.2-01 |  | MUST | system | scenario | Setting ENABLE_MUL internally enables PCPI and instantiates the picorv32_pcpi_mul core implementing the MUL[H[SU\|U]] instructions. *(when: ENABLE_MUL is set)* | keep |
| PM-T1.1.1.2-02 |  | MUST_NOT | system | scenario | The external PCPI interface must not be functional unless ENABLE_PCPI is also set, even when ENABLE_MUL or ENABLE_FAST_MUL internally enables PCPI. *(when: ENABLE_MUL or ENABLE_FAST_MUL is set but ENABLE_PCPI is not set)* | keep |
| PM-T1.1.1.3-01 |  | MUST | system | scenario | Setting ENABLE_FAST_MUL internally enables PCPI and instantiates the picorv32_pcpi_fast_mul core implementing the MUL[H[SU\|U]] instructions. *(when: ENABLE_FAST_MUL is set)* | keep |
| PM-T1.1.1.3-02 |  | MUST | system | scenario | When both ENABLE_MUL and ENABLE_FAST_MUL are set, ENABLE_MUL is ignored and the fast multiplier core is instantiated. *(when: both ENABLE_MUL and ENABLE_FAST_MUL are set)* | keep |
| PM-T1.1.1.3-03 |  | MUST | system | scenario | With ENABLE_MUL, a MUL instruction executes in 40 cycles and a MULH[SU\|U] instruction executes in 72 cycles. *(when: ENABLE_MUL is activated (picorv32_pcpi_mul used))* | keep |
| PM-T1.1-01 |  | MUST | master | scenario | The PicoRV32 core asserts pcpi_valid and outputs the instruction word on pcpi_insn when an unsupported instruction is encountered with PCPI activated. *(when: an unsupported instruction is encountered and PCPI is activated)* | fix: check both->scenario |
| PM-T1.1-02 |  | MUST | master | scenario | The PicoRV32 core decodes the rs1 and rs2 fields and outputs the values of those registers on pcpi_rs1 and pcpi_rs2 while pcpi_valid is asserted. *(when: pcpi_valid is asserted)* | fix: check both->scenario |
| PM-T1.1-04 |  | MUST | slave | scenario | An external PCPI core that executes the instruction asserts pcpi_ready when execution of the instruction is finished. *(when: PCPI core accepts and finishes executing an instruction)* | keep |
| PM-T1.1-05 |  | MAY | slave | scenario | A PCPI core may optionally write a result value to pcpi_rd and assert pcpi_wr when completing the instruction. *(when: PCPI core finishes an instruction)* | keep |
| PM-T1.1-06 |  | MUST | master | scenario | The PicoRV32 core decodes the rd field of the instruction and writes the value from pcpi_rd to that register. *(when: pcpi_ready is asserted with pcpi_wr asserted)* | keep |
| PM-T1.1-07 |  | MUST | master | scenario | If no PCPI core acknowledges the instruction within 16 clock cycles of pcpi_valid, the core raises an illegal instruction exception and calls the interrupt handler. *(when: no external PCPI core acknowledges the instruction within 16 clock cycles)* | keep |
| PM-T1.1-08 |  | SHOULD | slave | scenario | A PCPI core needing more than a couple of cycles should assert pcpi_wait as soon as the instruction has been decoded successfully. *(when: PCPI core needs more than a couple of cycles to execute an instruction)* | keep |
| PM-T1.1-09 |  | SHOULD | slave | assertion | A PCPI core that asserted pcpi_wait should keep pcpi_wait asserted until it asserts pcpi_ready. *(when: PCPI core has asserted pcpi_wait)* | keep |
| PM-T1.1-10 |  | MUST_NOT | master | scenario | The PicoRV32 core must not raise an illegal instruction exception for an instruction while pcpi_wait is asserted by a PCPI core. *(when: pcpi_wait is asserted by a PCPI core)* | keep |

## riscv_m_extension.adoc

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| RVM-T1.1-01 |  | MUST | system | scenario | mul multiplies XLEN-bit rs1 by XLEN-bit rs2 and writes the lower XLEN bits of the product to the destination register. *(when: mul instruction)* | keep |
| RVM-T1.1-02 |  | MUST | system | scenario | mulh writes the upper XLEN bits of the full 2×XLEN-bit signed×signed product of rs1 and rs2 to the destination register. *(when: mulh instruction)* | keep |
| RVM-T1.1-03 |  | MUST | system | scenario | mulhu writes the upper XLEN bits of the full 2×XLEN-bit unsigned×unsigned product of rs1 and rs2 to the destination register. *(when: mulhu instruction)* | keep |
| RVM-T1.1-04 |  | MUST | system | scenario | mulhsu writes the upper XLEN bits of the full 2×XLEN-bit product of signed rs1 by unsigned rs2 to the destination register. *(when: mulhsu instruction)* | keep |
| RVM-T1.1-05 |  | SHOULD | any | none | Software should use the sequence mulh rdh,rs1,rs2 followed by mul rdl,rs1,rs2. *(when: both high and low bits of the same product are required)* | keep |
| RVM-T1.1-06 |  | MAY | any | none | mulhu or mulhsu may be used instead of mulh in the recommended high/low multiply sequence when appropriate. *(when: both high and low bits of the same product are required)* | keep |
| RVM-T1.1-07 |  | MUST | any | none | The source register specifiers rs1 and rs2 must appear in the same order in both instructions of the high/low multiply sequence. *(when: recommended mulh/mul fusible sequence)* | keep |
| RVM-T1.1-08 |  | MUST_NOT | any | none | In the high/low multiply sequence, rdh must not be the same register as rs1 or rs2. *(when: recommended mulh/mul fusible sequence)* | keep |
| RVM-T1.1-09 |  | MAY | system | scenario | Microarchitectures may fuse the mulh/mul sequence into a single multiply operation instead of performing two separate multiplies. *(when: recommended mulh/mul sequence is used)* | keep |
| RVM-T1.1-10 |  | MUST | system | scenario | mulw multiplies the lower 32 bits of the source registers and writes the sign extension of the lower 32 bits of the result to the destination register. *(when: mulw instruction in RV64)* | keep |
| RVM-T1.1-11 |  | MUST | any | none | Signed arguments must be proper 32-bit signed values and unsigned arguments must have their upper 32 bits clear. *(when: RV64, using mul to obtain the upper 32 bits of a 64-bit product)* | keep |
| RVM-T1.2-01 |  | MUST | system | scenario | div and divu perform XLEN-bit signed and unsigned integer division of rs1 by rs2 respectively, rounding towards zero. *(when: div or divu instruction)* | keep |
| RVM-T1.2-02 |  | MUST | system | scenario | rem and remu return the remainder of the corresponding signed and unsigned division of rs1 by rs2. *(when: rem or remu instruction)* | keep |
| RVM-T1.2-03 |  | MUST | system | scenario | The sign of a nonzero rem result equals the sign of the dividend. *(when: rem result is nonzero)* | keep |
| RVM-T1.2-04 |  | MUST | system | scenario | Results satisfy dividend = divisor × quotient + remainder. *(when: signed or unsigned division without overflow)* | keep |
| RVM-T1.2-05 |  | SHOULD | any | none | Software should use div rdq,rs1,rs2 followed by rem rdr,rs1,rs2; divu and remu may be used if appropriate. *(when: both quotient and remainder of the same division are required)* | keep |
| RVM-T1.2-06 |  | MUST_NOT | any | none | In the quotient/remainder sequence, rdq must not be the same register as rs1 or rs2. *(when: recommended div/rem fusible sequence)* | keep |
| RVM-T1.2-07 |  | MAY | system | scenario | Microarchitectures may fuse the div/rem sequence into a single divide operation instead of performing two separate divides. *(when: recommended div/rem sequence is used)* | keep |
| RVM-T1.2-08 |  | MUST | system | scenario | divw and divuw divide the lower 32 bits of rs1 by the lower 32 bits of rs2 (signed/unsigned), placing the 32-bit quotient sign-extended to 64 bits in rd. *(when: divw or divuw instruction in RV64)* | keep |
| RVM-T1.2-09 |  | MUST | system | scenario | remw and remuw return the signed and unsigned 32-bit remainder, always sign-extended to 64 bits, including on a divide by zero. *(when: remw or remuw instruction in RV64)* | keep |
| RVM-T1.2-10 |  | MUST | system | scenario | Division by zero returns a quotient with all bits set (2^L-1 for divu/divuw, −1 for div/divw) and a remainder equal to the dividend. *(when: divisor is zero)* | keep |
| RVM-T1.2-11 |  | MUST | system | scenario | Signed division overflow returns a quotient equal to the dividend -2^(L-1) for div/divw and a remainder of zero for rem/remw. *(when: signed division of -2^(L-1) by −1 (overflow))* | keep |

## riscv_rv32m_listing.adoc

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| RVL-T1-01 |  | SHOULD_NOT | system | none | Custom instruction-set extensions should avoid using major opcodes marked _reserved_, as these might be used by future standard extensions. *(when: When defining custom instruction-set extensions)* | keep |
| RVL-T1-03 |  | SHOULD | system | none | Custom instruction-set extensions within the base 32-bit instruction format should use the major opcodes _custom-0_ through _custom-3_. *(when: When defining custom instruction-set extensions within the base 32-bit instruction format)* | keep |

## Rejected

| ID | Statement | Reason |
|---|---|---|
| PM-T1-01 | The Pico Co-Processor Interface may be used to implement non-branching instructions in an external coprocessor core. | General feature description ('can be used'); nothing concrete to verify or exercise. |
| PM-T1.1-03 | An external PCPI core may decode and execute the instruction presented on pcpi_insn while pcpi_valid is asserted. | Describes capability of an external core ('can decode, execute'); no verifiable requirement beyond PM-T1.1-04. |
| RVL-T1-02 | Future standard extensions will avoid the major opcodes marked _custom-0_ through _custom-3_. | Câu trích dẫn chỉ là cam kết của RISC-V về các extension chuẩn trong tương lai. Nó không đặt yêu cầu gì cho một thiết kế hiện tại. Không có gì để kiểm hay chạy thử trên phần cứng. Phần dùng được của câu này đã có trong RVL-T1-03. |
| RVL-T1-04 | The optional compressed instruction-set extension C may be added to RV32G or RV64G, forming RV32GC and RV64GC. | Câu này chỉ giới thiệu extension C là tùy chọn và nêu lợi ích của nó. Nó không đặt yêu cầu hay ràng buộc nào cho một thiết kế RV32M, nên không có gì để kiểm hay chạy thử. |
