# Extracted rules - c_pcpi_mul_Design_Specification.md

```
rules: 16  by strength {'MAY': 3, 'MUST': 9, 'MUST_NOT': 2, 'SHOULD': 2}  by check {'none': 1, 'scenario': 12, 'both': 2, 'assertion': 1}
normative sentences: 7  cited 7  skipped 0  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 1 (0 from cache)  cost US$0.0515  tokens in 4832 out 3585
```


## T1 PicoRV32 PCPI multiplication core

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| PM-T1-01 | MAY | system | none | The Pico Co-Processor Interface may be used to implement non-branching instructions in an external coprocessor core. *(when: PCPI feature is enabled)* | T1:s1, T1.1:s1 (p5) |

## T1.1.1.2 ENABLE_MUL (default = 0)

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| PM-T1.1.1.2-01 | MUST | system | scenario | Setting ENABLE_MUL internally enables PCPI and instantiates the picorv32_pcpi_mul core implementing the MUL[H[SU\|U]] instructions. *(when: ENABLE_MUL is set)* | T1.1.1.2:s1 (p29) |
| PM-T1.1.1.2-02 | MUST_NOT | system | scenario | The external PCPI interface must not be functional unless ENABLE_PCPI is also set, even when ENABLE_MUL or ENABLE_FAST_MUL internally enables PCPI. *(when: ENABLE_MUL or ENABLE_FAST_MUL is set but ENABLE_PCPI is not set)* | T1.1.1.2:s2, T1.1.1.3:s2 (p29) |

## T1.1.1.3 ENABLE_FAST_MUL (default = 0)

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| PM-T1.1.1.3-01 | MUST | system | scenario | Setting ENABLE_FAST_MUL internally enables PCPI and instantiates the picorv32_pcpi_fast_mul core implementing the MUL[H[SU\|U]] instructions. *(when: ENABLE_FAST_MUL is set)* | T1.1.1.3:s1 (p35) |
| PM-T1.1.1.3-02 | MUST | system | scenario | When both ENABLE_MUL and ENABLE_FAST_MUL are set, ENABLE_MUL is ignored and the fast multiplier core is instantiated. *(when: both ENABLE_MUL and ENABLE_FAST_MUL are set)* | T1.1.1.3:s3 (p39) |
| PM-T1.1.1.3-03 | MUST | system | scenario | With ENABLE_MUL, a MUL instruction executes in 40 cycles and a MULH[SU\|U] instruction executes in 72 cycles. *(when: ENABLE_MUL is activated (picorv32_pcpi_mul used))* | T1.1.1.3:s4 (p42) |

## T1.1 Pico Co-Processor Interface (PCPI)

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| PM-T1.1-01 | MUST | master | both | The PicoRV32 core asserts pcpi_valid and outputs the instruction word on pcpi_insn when an unsupported instruction is encountered with PCPI activated. *(when: an unsupported instruction is encountered and PCPI is activated)* | T1.1:s3 (p60) |
| PM-T1.1-02 | MUST | master | both | The PicoRV32 core decodes the rs1 and rs2 fields and outputs the values of those registers on pcpi_rs1 and pcpi_rs2 while pcpi_valid is asserted. *(when: pcpi_valid is asserted)* | T1.1:s3 (p60) |
| PM-T1.1-03 | MAY | slave | scenario | An external PCPI core may decode and execute the instruction presented on pcpi_insn while pcpi_valid is asserted. *(when: pcpi_valid is asserted)* | T1.1:s4 (p66) |
| PM-T1.1-04 | MUST | slave | scenario | An external PCPI core that executes the instruction asserts pcpi_ready when execution of the instruction is finished. *(when: PCPI core accepts and finishes executing an instruction)* | T1.1:s4 (p66) |
| PM-T1.1-05 | MAY | slave | scenario | A PCPI core may optionally write a result value to pcpi_rd and assert pcpi_wr when completing the instruction. *(when: PCPI core finishes an instruction)* | T1.1:s5 (p66) |
| PM-T1.1-06 | MUST | master | scenario | The PicoRV32 core decodes the rd field of the instruction and writes the value from pcpi_rd to that register. *(when: pcpi_ready is asserted with pcpi_wr asserted)* | T1.1:s6 (p66) |
| PM-T1.1-07 | MUST | master | scenario | If no PCPI core acknowledges the instruction within 16 clock cycles of pcpi_valid, the core raises an illegal instruction exception and calls the interrupt handler. *(when: no external PCPI core acknowledges the instruction within 16 clock cycles)* | T1.1:s7 (p72) |
| PM-T1.1-08 | SHOULD | slave | scenario | A PCPI core needing more than a couple of cycles should assert pcpi_wait as soon as the instruction has been decoded successfully. *(when: PCPI core needs more than a couple of cycles to execute an instruction)* | T1.1:s8 (p72) |
| PM-T1.1-09 | SHOULD | slave | assertion | A PCPI core that asserted pcpi_wait should keep pcpi_wait asserted until it asserts pcpi_ready. *(when: PCPI core has asserted pcpi_wait)* | T1.1:s8 (p72) |
| PM-T1.1-10 | MUST_NOT | master | scenario | The PicoRV32 core must not raise an illegal instruction exception for an instruction while pcpi_wait is asserted by a PCPI core. *(when: pcpi_wait is asserted by a PCPI core)* | T1.1:s9 (p72) |
