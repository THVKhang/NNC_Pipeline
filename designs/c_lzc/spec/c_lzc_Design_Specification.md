<!-- From https://github.com/pulp-platform/common_cells, commit e73baaec2ca665cd80c3c384e9258e35242b829c. README.md line 76 (the module table row), and the documentation comments (///) of src/cc_lzc.sv, lines 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 23, 24, 27, 29, 31, verbatim. Title lines written for NNC Pipeline. Licence: SHL-0.51. -->

# cc_lzc: leading/trailing-zero counter

From the module table of the README: Leading/trailing-zero counter.

## Description

A trailing zero counter / leading zero counter.
Set MODE to LZC_TRAILING_ZERO_CNT for trailing zero counter => cnt_o is the number of trailing zeros (from the LSB)
Set MODE to LZC_LEADING_ZERO_CNT for leading zero counter  => cnt_o is the number of leading zeros  (from the MSB)
If the input does not contain a one, `empty_o` is asserted. Additionally `cnt_o` contains
the maximum number of zeros - 1. For example:
in_i = 000_0000, empty_o = 1, cnt_o = 6 (mode = LZC_TRAILING_ZERO_CNT)
in_i = 000_0001, empty_o = 0, cnt_o = 0 (mode = LZC_TRAILING_ZERO_CNT)
in_i = 000_1000, empty_o = 0, cnt_o = 3 (mode = LZC_TRAILING_ZERO_CNT)
Furthermore, this unit contains a more efficient implementation for Verilator (simulation only).
This speeds up simulation significantly.
The width of the input vector.
Trailing or leading zero mode selection
Dependent parameter. Do **not** change!

Width of the output signal with the zero count.
Input vector to be counted.
Count of the leading / trailing zeros.
Counter is empty: Asserted if all bits in in_i are zero.
