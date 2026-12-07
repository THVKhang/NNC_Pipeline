# Third-party material / Tài liệu của bên thứ ba

ROADMAP 35 of docs/ROADMAP.md: a run of the flow on a medium module of the input corpus it was not written for, through `nnc run` (the inbox), with real agents and no hand edit. Only the documentation of the source repository is given to the flow. Every intervention is recorded in `work/blind_run.md`.

**RTL**: [common_cells](https://github.com/pulp-platform/common_cells), commit `e73baaec2ca665cd80c3c384e9258e35242b829c`, licence Solderpad Hardware License 0.51 (`LICENSE-SHL-0.51`). Copied unchanged (the headers of `include/` were given in `rtl/include/`; `nnc adapt` copied the ones the RTL includes to `rtl/common_cells/`, keeping their folder). `cc_lzc.sv` and `cc_pkg.sv` are the sub-module and package `cc_rr_arb_tree` uses:

| File | Path in the source | SHA-256 |
|---|---|---|
| `rtl/cc_lzc.sv` | `src/cc_lzc.sv` | `62119065b214b01d98f47d8c2f342e16cae537e3eacfc41bfd5f4b709482f51e` |
| `rtl/cc_pkg.sv` | `src/cc_pkg.sv` | `8fe1d23d619f4e11643d9a2c44a1a6f18b088f45888fca0ba7ef75e3f6872f92` |
| `rtl/cc_rr_arb_tree.sv` | `src/cc_rr_arb_tree.sv` | `cea96e049d8f7d564f381750607eeaa47371cb2fc6624e178e45f3e175ed6c79` |
| `rtl/common_cells/assertions.svh` | `include/common_cells/assertions.svh` | `e9606c554d2562f2d282455a676503dd14655da51774c7069ee59773061b4a31` |
| `rtl/common_cells/deprecated/registers.svh` | `include/common_cells/deprecated/registers.svh` | `be67e5fa153d49da2c35cba286fedc94bbdde8d873bd2c6d3a58f3b78b4d1754` |
| `rtl/common_cells/registers.svh` | `include/common_cells/registers.svh` | `cd2133df2638447e7d55e4b3b16e4e856cb21d53bea03b35985f31abfecaa868` |
| `rtl/include/common_cells/assertions.svh` | `include/common_cells/assertions.svh` | `e9606c554d2562f2d282455a676503dd14655da51774c7069ee59773061b4a31` |
| `rtl/include/common_cells/deprecated/registers.svh` | `include/common_cells/deprecated/registers.svh` | `be67e5fa153d49da2c35cba286fedc94bbdde8d873bd2c6d3a58f3b78b4d1754` |
| `rtl/include/common_cells/registers.svh` | `include/common_cells/registers.svh` | `cd2133df2638447e7d55e4b3b16e4e856cb21d53bea03b35985f31abfecaa868` |

**Specification**: `spec/c_rr_arb_tree_Design_Specification.md`: the row of `cc_rr_arb_tree` in the module table of README.md, and the documentation comments (`///`) of `src/cc_rr_arb_tree.sv` (module description, then each parameter and port comment under its declaration), comment marks removed, verbatim, under a title line and section headings written for NNC Pipeline. The text is unchanged; the first line is a comment naming the source.
