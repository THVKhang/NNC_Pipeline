# Extracted rules - riscv_rv32m_listing.adoc

```
rules: 4  by strength {'SHOULD_NOT': 1, 'MUST_NOT': 1, 'SHOULD': 1, 'MAY': 1}  by check {'none': 4}
normative sentences: 4  cited 3  skipped 1  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 1 (0 from cache)  cost US$0.0271  tokens in 4634 out 1197
```


## T1 RV32/64G Instruction Set Listings

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| RVL-T1-01 | SHOULD_NOT | system | none | Custom instruction-set extensions should avoid using major opcodes marked _reserved_, as these might be used by future standard extensions. *(when: When defining custom instruction-set extensions)* | T1:s11 (p15) |
| RVL-T1-02 | MUST_NOT | system | none | Future standard extensions will avoid the major opcodes marked _custom-0_ through _custom-3_. *(when: When defining future standard extensions)* | T1:s12 (p15) |
| RVL-T1-03 | SHOULD | system | none | Custom instruction-set extensions within the base 32-bit instruction format should use the major opcodes _custom-0_ through _custom-3_. *(when: When defining custom instruction-set extensions within the base 32-bit instruction format)* | T1:s12 (p15) |
| RVL-T1-04 | MAY | system | none | The optional compressed instruction-set extension C may be added to RV32G or RV64G, forming RV32GC and RV64GC. | T1:s14 (p17) |
