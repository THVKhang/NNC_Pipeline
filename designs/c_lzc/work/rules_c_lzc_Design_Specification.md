# Extracted rules - c_lzc_Design_Specification.md

```
rules: 6  by strength {'MUST': 4, 'MUST_NOT': 2}  by check {'assertion': 5, 'none': 1}
normative sentences: 0  cited 0  skipped 0  uncovered 0 (after first pass: 0)
invalid sentence IDs returned by the agent: 0
calls: 1 (1 from cache)  cost US$0.0  tokens in 0 out 0
```


## T1.1 Description

| ID | Str. | Actor | Check | Statement | Source (p.) |
|---|---|---|---|---|---|
| LZ-T1.1-01 | MUST | slave | assertion | cnt_o must equal the number of trailing zeros of in_i counted from the LSB. *(when: MODE is LZC_TRAILING_ZERO_CNT and in_i contains at least one 1)* | T1.1:s2 (p9) |
| LZ-T1.1-02 | MUST | slave | assertion | cnt_o must equal the number of leading zeros of in_i counted from the MSB. *(when: MODE is LZC_LEADING_ZERO_CNT and in_i contains at least one 1)* | T1.1:s2 (p9) |
| LZ-T1.1-03 | MUST | slave | assertion | empty_o must be asserted when in_i contains no bit set to one. *(when: all bits of in_i are zero)* | T1.1:s2, T1.1:s12 (p9) |
| LZ-T1.1-04 | MUST | slave | assertion | cnt_o must equal the maximum number of zeros minus 1, i.e. the in_i width minus 1. *(when: in_i is all zeros (empty_o asserted))* | T1.1:s3, T1.1:s4 (p9) |
| LZ-T1.1-05 | MUST_NOT | slave | assertion | empty_o must not be asserted when any bit of in_i is one. *(when: in_i contains at least one 1)* | T1.1:s4, T1.1:s12 (p9) |
| LZ-T1.1-06 | MUST_NOT | system | none | The dependent parameter defining the width of the cnt_o output must not be changed by the user. *(when: at instantiation)* | T1.1:s7, T1.1:s8, T1.1:s9 (p9) |
