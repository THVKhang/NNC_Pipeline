# Third-party material / Tài liệu của bên thứ ba

ROADMAP 30 of docs/ROADMAP.md: a run of the flow on a module of the input corpus it was not written for, through `nnc run` (the inbox), with real agents and no hand edit. Only the documentation of the source repository (and, for the standard it names, the public specification) is given to the flow. Every intervention is recorded in `work/blind_run.md`.

**RTL**: [picorv32](https://github.com/YosysHQ/picorv32), commit `ef203c2b0a3fb793280f5114941416c425c5b461`, licence ISC (`LICENSE-ISC`). Copied unchanged:

| File | Path in the source | SHA-256 |
|---|---|---|
| `rtl/picorv32.v` | `picorv32.v` | `0836050971b3c6cdd28ac3b1e5719a67fb645161912bef1e472e63995ceb0622` |

**Specification**: `spec/c_pcpi_mul_Design_Specification.md`: excerpt of README.md, verbatim: lines 84-87, 97-112, 253-266, 364-365 and 452-485 (the PCPI sentences of the introduction, the module table of picorv32.v, ENABLE_MUL and ENABLE_FAST_MUL, the MUL cycle counts, the PCPI section), under a title line written for NNC Pipeline. The text is unchanged; the first line is a comment naming the source.

**Standards**:

| File | Source | Licence |
|---|---|---|
| `spec/standards/riscv_m_extension.adoc` | [riscv/riscv-isa-manual](https://github.com/riscv/riscv-isa-manual), commit `3142f66fd71c7ea0326b3687072318aedab587f8`: `src/unpriv/m-st-ext.adoc`, unchanged (it includes two wavedrom images, see below) | CC-BY-4.0 (`LICENSE-CC-BY-4.0`) |
| `spec/standards/riscv_rv32m_listing.adoc` | Same commit: `src/unpriv/rv-32-64g.adoc`, excerpt (lines 1-58 and 152-165, verbatim) | CC-BY-4.0 (`LICENSE-CC-BY-4.0`) |

The RISC-V Instruction Set Manual, © RISC-V International, licensed under the Creative Commons Attribution 4.0 International License (https://creativecommons.org/licenses/by/4.0/). Changes: the listing file is an excerpt (lines named in its first comment); nothing else is changed.

The two wavedrom images the M-extension chapter includes were not given: the inbox takes documents, not their images (the text that refers to them is unchanged).
