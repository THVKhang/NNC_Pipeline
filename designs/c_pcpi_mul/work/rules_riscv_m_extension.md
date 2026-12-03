# Extracted rules - riscv_m_extension.adoc

```
rules: 22  by strength {'MUST': 15, 'SHOULD': 2, 'MAY': 3, 'MUST_NOT': 2}  by check {'scenario': 15, 'none': 7}
normative sentences: 11  cited 9  skipped 2  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 1 (0 from cache)  cost US$0.056  tokens in 5366 out 3813
```


## T1.1 Multiplication Operations

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RVM-T1.1-01 | MUST | system | scenario | mul multiplies XLEN-bit rs1 by XLEN-bit rs2 and writes the lower XLEN bits of the product to the destination register. *(when: mul instruction)* | T1.1:s2 (p12) |
| RVM-T1.1-02 | MUST | system | scenario | mulh writes the upper XLEN bits of the full 2×XLEN-bit signed×signed product of rs1 and rs2 to the destination register. *(when: mulh instruction)* | T1.1:s2 (p12) |
| RVM-T1.1-03 | MUST | system | scenario | mulhu writes the upper XLEN bits of the full 2×XLEN-bit unsigned×unsigned product of rs1 and rs2 to the destination register. *(when: mulhu instruction)* | T1.1:s2 (p12) |
| RVM-T1.1-04 | MUST | system | scenario | mulhsu writes the upper XLEN bits of the full 2×XLEN-bit product of signed rs1 by unsigned rs2 to the destination register. *(when: mulhsu instruction)* | T1.1:s2 (p12) |
| RVM-T1.1-05 | SHOULD | any | none | Software should use the sequence mulh rdh,rs1,rs2 followed by mul rdl,rs1,rs2. *(when: both high and low bits of the same product are required)* | T1.1:s3 (p14) |
| RVM-T1.1-06 | MAY | any | none | mulhu or mulhsu may be used instead of mulh in the recommended high/low multiply sequence when appropriate. *(when: both high and low bits of the same product are required)* | T1.1:s3 (p14) |
| RVM-T1.1-07 | MUST | any | none | The source register specifiers rs1 and rs2 must appear in the same order in both instructions of the high/low multiply sequence. *(when: recommended mulh/mul fusible sequence)* | T1.1:s4 (p14) |
| RVM-T1.1-08 | MUST_NOT | any | none | In the high/low multiply sequence, rdh must not be the same register as rs1 or rs2. *(when: recommended mulh/mul fusible sequence)* | T1.1:s4 (p14) |
| RVM-T1.1-09 | MAY | system | scenario | Microarchitectures may fuse the mulh/mul sequence into a single multiply operation instead of performing two separate multiplies. *(when: recommended mulh/mul sequence is used)* | T1.1:s5 (p14) |
| RVM-T1.1-10 | MUST | system | scenario | mulw multiplies the lower 32 bits of the source registers and writes the sign extension of the lower 32 bits of the result to the destination register. *(when: mulw instruction in RV64)* | T1.1:s7 (p19) |
| RVM-T1.1-11 | MUST | any | none | Signed arguments must be proper 32-bit signed values and unsigned arguments must have their upper 32 bits clear. *(when: RV64, using mul to obtain the upper 32 bits of a 64-bit product)* | T1.1:s8 (p21) |

## T1.2 Division Operations

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RVM-T1.2-01 | MUST | system | scenario | div and divu perform XLEN-bit signed and unsigned integer division of rs1 by rs2 respectively, rounding towards zero. *(when: div or divu instruction)* | T1.2:s2 (p28) |
| RVM-T1.2-02 | MUST | system | scenario | rem and remu return the remainder of the corresponding signed and unsigned division of rs1 by rs2. *(when: rem or remu instruction)* | T1.2:s2 (p28) |
| RVM-T1.2-03 | MUST | system | scenario | The sign of a nonzero rem result equals the sign of the dividend. *(when: rem result is nonzero)* | T1.2:s3 (p28) |
| RVM-T1.2-04 | MUST | system | scenario | Results satisfy dividend = divisor × quotient + remainder. *(when: signed or unsigned division without overflow)* | T1.2:s4 (p30) |
| RVM-T1.2-05 | SHOULD | any | none | Software should use div rdq,rs1,rs2 followed by rem rdr,rs1,rs2; divu and remu may be used if appropriate. *(when: both quotient and remainder of the same division are required)* | T1.2:s5 (p33) |
| RVM-T1.2-06 | MUST_NOT | any | none | In the quotient/remainder sequence, rdq must not be the same register as rs1 or rs2. *(when: recommended div/rem fusible sequence)* | T1.2:s6 (p33) |
| RVM-T1.2-07 | MAY | system | scenario | Microarchitectures may fuse the div/rem sequence into a single divide operation instead of performing two separate divides. *(when: recommended div/rem sequence is used)* | T1.2:s7 (p33) |
| RVM-T1.2-08 | MUST | system | scenario | divw and divuw divide the lower 32 bits of rs1 by the lower 32 bits of rs2 (signed/unsigned), placing the 32-bit quotient sign-extended to 64 bits in rd. *(when: divw or divuw instruction in RV64)* | T1.2:s8 (p35) |
| RVM-T1.2-09 | MUST | system | scenario | remw and remuw return the signed and unsigned 32-bit remainder, always sign-extended to 64 bits, including on a divide by zero. *(when: remw or remuw instruction in RV64)* | T1.2:s8, T1.2:s9 (p35) |
| RVM-T1.2-10 | MUST | system | scenario | Division by zero returns a quotient with all bits set (2^L-1 for divu/divuw, −1 for div/divw) and a remainder equal to the dividend. *(when: divisor is zero)* | T1.2:s11, T1.2:s16, T1.2:s17 (p35) |
| RVM-T1.2-11 | MUST | system | scenario | Signed division overflow returns a quotient equal to the dividend -2^(L-1) for div/divw and a remainder of zero for rem/remw. *(when: signed division of -2^(L-1) by −1 (overflow))* | T1.2:s12, T1.2:s13, T1.2:s16, T1.2:s18 (p35) |
