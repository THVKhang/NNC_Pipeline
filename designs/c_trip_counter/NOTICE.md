# Third-party material / Tài liệu của bên thứ ba

ROADMAP 30 of docs/ROADMAP.md: a run of the flow on a module of the input corpus it was not written for, through `nnc run` (the inbox), with real agents and no hand edit. Only the documentation of the source repository (and, for the standard it names, the public specification) is given to the flow. Every intervention is recorded in `work/blind_run.md`.

**RTL**: [common_cells](https://github.com/pulp-platform/common_cells), commit `e73baaec2ca665cd80c3c384e9258e35242b829c`, licence Solderpad Hardware License 0.51 (`LICENSE-SHL-0.51`). Copied unchanged (the headers of `include/` were given in `rtl/include/`; `nnc adapt` copied the ones the RTL includes to `rtl/common_cells/`, keeping their folder):

| File | Path in the source | SHA-256 |
|---|---|---|
| `rtl/cc_trip_counter.sv` | `src/cc_trip_counter.sv` | `83fad878c426684c6cbaa009d49281348ed0fedb2982d3a7a267406583146d62` |
| `rtl/cc_delta_counter.sv` | `src/cc_delta_counter.sv` | `ba2900788fb1a81dd6612704060b3ebc94225eea66e2cf50131ac9aae1bc69cf` |
| `rtl/common_cells/assertions.svh` | `include/common_cells/assertions.svh` | `e9606c554d2562f2d282455a676503dd14655da51774c7069ee59773061b4a31` |
| `rtl/common_cells/deprecated/registers.svh` | `include/common_cells/deprecated/registers.svh` | `be67e5fa153d49da2c35cba286fedc94bbdde8d873bd2c6d3a58f3b78b4d1754` |
| `rtl/common_cells/registers.svh` | `include/common_cells/registers.svh` | `cd2133df2638447e7d55e4b3b16e4e856cb21d53bea03b35985f31abfecaa868` |
| `rtl/include/common_cells/assertions.svh` | `include/common_cells/assertions.svh` | `e9606c554d2562f2d282455a676503dd14655da51774c7069ee59773061b4a31` |
| `rtl/include/common_cells/deprecated/registers.svh` | `include/common_cells/deprecated/registers.svh` | `be67e5fa153d49da2c35cba286fedc94bbdde8d873bd2c6d3a58f3b78b4d1754` |
| `rtl/include/common_cells/registers.svh` | `include/common_cells/registers.svh` | `cd2133df2638447e7d55e4b3b16e4e856cb21d53bea03b35985f31abfecaa868` |

**Specification**: `spec/c_trip_counter_Design_Specification.md`: the row of `cc_trip_counter` in the module table of README.md and the description comment at the head of `src/cc_trip_counter.sv` (lines 13-44, comment marks removed), verbatim, under a title line written for NNC Pipeline. The text is unchanged; the first line is a comment naming the source.
