# Rules for review (Gate 1)

```
rules in 6: kept 5 (fixed 0), merged 0, rejected 1, unreviewed 0; open questions 1 (raised 2, answered from the documents 1, duplicates 0)
calls: 2 (2 from cache)  cost US$0.0
```

Approve with `nnc gate approve <design> G1_rules --by <name>` after reading this sheet.

## Open questions (the designer decides: `nnc answer <design> <n> "<decision>" --by <name>`)

1. For WIDTH=1, what is the width of cnt_o, and is cnt_o required to be 0 when in_i=0 (WIDTH-1=0)? (LZ-T1.1-04, LZ-T1.1-03) — *The spec never gives the width of cnt_o. T1.1:s9 only says 'Width of the output signal with the zero count', with no formula such as clog2(WIDTH) and no minimum of 1 bit. It also says nothing specific about WIDTH=1. The designer must define the cnt_o width formula for WIDTH=1 and confirm that cnt_o=0 when in_i=0. WIDTH-1=0 would follow from T1.1:s3, but only if cnt_o actually exists for WIDTH=1.*
   - **Decision:** none yet

## Questions answered by the documents

- The all-zero example (cnt_o = WIDTH-1) is given only for LZC_TRAILING_ZERO_CNT. Does cnt_o also equal WIDTH-1 for an all-zero input in LZC_LEADING_ZERO_CNT mode? → Yes. The rule that cnt_o holds the maximum number of zeros minus 1 (WIDTH-1) when the input has no one is stated generally and is not tied to a mode, so it also applies to LZC_LEADING_ZERO_CNT. The all-zero example only illustrates trailing mode. [T1.1:s2, T1.1:s3]


## c_lzc_Design_Specification.md

| ID | Spec ref | Str. | Actor | Check | Statement | Review |
|---|---|---|---|---|---|---|
| LZ-T1.1-01 |  | MUST | slave | assertion | cnt_o must equal the number of trailing zeros of in_i counted from the LSB. *(when: MODE is LZC_TRAILING_ZERO_CNT and in_i contains at least one 1)* | keep |
| LZ-T1.1-02 |  | MUST | slave | assertion | cnt_o must equal the number of leading zeros of in_i counted from the MSB. *(when: MODE is LZC_LEADING_ZERO_CNT and in_i contains at least one 1)* | keep |
| LZ-T1.1-03 |  | MUST | slave | assertion | empty_o must be asserted when in_i contains no bit set to one. *(when: all bits of in_i are zero)* | keep |
| LZ-T1.1-04 |  | MUST | slave | assertion | cnt_o must equal the maximum number of zeros minus 1, i.e. the in_i width minus 1. *(when: in_i is all zeros (empty_o asserted))* | keep |
| LZ-T1.1-05 |  | MUST_NOT | slave | assertion | empty_o must not be asserted when any bit of in_i is one. *(when: in_i contains at least one 1)* | keep |

## Rejected

| ID | Statement | Reason |
|---|---|---|
| LZ-T1.1-06 | The dependent parameter defining the width of the cnt_o output must not be changed by the user. | 'Dependent parameter. Do not change!' is only a note to the user about instantiation. It gives no hardware behaviour to verify or exercise (check=none), and the quote is mixed up with the MODE parameter description. |
