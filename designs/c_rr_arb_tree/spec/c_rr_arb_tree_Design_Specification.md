<!-- From https://github.com/pulp-platform/common_cells, commit e73baaec2ca665cd80c3c384e9258e35242b829c. README.md line 81 (the module table row), and the documentation comments (///) of src/cc_rr_arb_tree.sv, lines 19-110, verbatim (the comment marks removed), each parameter and port comment under its declaration. Title line and section headings written for NNC Pipeline. Licence: SHL-0.51. -->

# cc_rr_arb_tree

From the module table of the README: Round-robin arbiter for req/gnt and vld/rdy interfaces with optional priority

## Description

The cc_rr_arb_tree employs non-starving round robin-arbitration - i.e., the priorities
rotate each cycle.

## Fair vs. unfair Arbitration

This refers to fair throughput distribution when not all inputs have active requests.
This module has an internal state `rr_q` which defines the highest priority input. (When
`ExtPrio` is `1'b1` this state is provided from the outside.) The arbitration tree will
choose the input with the same index as currently defined by the state if it has an active
request. Otherwise a *random* other active input is selected. The parameter `FairArb` is used
to distinguish between two methods of calculating the next state.
* `1'b0`: The next state is calculated by advancing the current state by one. This leads to the
          state being calculated without the context of the active request. Leading to an
          unfair throughput distribution if not all inputs have active requests.
* `1'b1`: The next state jumps to the next unserved request with higher index.
          This is achieved by using two trailing-zero-counters (`cc_lzc`). The upper has the masked
          `req_i` signal with all indices which will have a higher priority in the next state.
          The trailing zero count defines the input index with the next highest priority after
          the current one is served. When the upper is empty the lower `cc_lzc` provides the
          wrapped index if there are outstanding requests with lower or same priority.
The implication of throughput fairness on the module timing are:
* The trailing zero counter (`cc_lzc`) has a loglog relation of input to output timing. This means
  that in this module the input to register path scales with Log(Log(`NumIn`)).
* The `cc_rr_arb_tree` data multiplexing scales with Log(`NumIn`). This means that the input to output
  timing path of this module also scales scales with Log(`NumIn`).
This implies that in this module the input to output path is always longer than the input to
register path. As the output data usually also terminates in a register the parameter `FairArb`
only has implications on the area. When it is `1'b0` a static plus one adder is instantiated.
If it is `1'b1` two `cc_lzc`, a masking logic stage and a two input multiplexer are instantiated.
However these are small in respect of the data multiplexers needed, as the width of the `req_i`
signal is usually less as than `DataWidth`.

## Parameters

### `parameter int unsigned NumIn      = 64`

Number of inputs to be arbitrated.

### `parameter int unsigned DataWidth  = 32`

Data width of the payload in bits. Not needed if `data_t` is overwritten.

### `parameter type         data_t     = logic [DataWidth-1:0]`

Data type of the payload, can be overwritten with custom type. Only use of `DataWidth`.

### `parameter bit          ExtPrio    = 1'b0`

The `ExtPrio` option allows to override the internal round robin counter via the
`rr_i` signal. This can be useful in case multiple arbiters need to have
rotating priorities that are operating in lock-step. If static priority arbitration
is needed, just connect `rr_i` to '0.

Set to 1'b1 to enable.

### `parameter bit          AxiVldRdy  = 1'b0`

If `AxiVldRdy` is set, the req/gnt signals are compliant with the AXI style vld/rdy
handshake. Namely, upstream vld (req) must not depend on rdy (gnt), as it can be deasserted
again even though vld is asserted. Enabling `AxiVldRdy` leads to a reduction of arbiter
delay and area.

Set to `1'b1` to treat req/gnt as vld/rdy.

### `parameter bit          LockIn     = 1'b0`

The `LockIn` option prevents the arbiter from changing the arbitration
decision when the arbiter is disabled. I.e., the index of the first request
that wins the arbitration will be locked in case the destination is not
able to grant the request in the same cycle.

Set to `1'b1` to enable.

### `parameter bit          FairArb    = 1'b1`

When set, ensures that throughput gets distributed evenly between all inputs.

Set to `1'b0` to disable.

### `localparam int unsigned IdxWidth   = (NumIn > 32'd1) ? unsigned'($clog2(NumIn)) : 32'd1`

Dependent parameter, do **not** overwrite.
Width of the arbitration priority signal and the arbitrated index.

### `localparam type         idx_t      = logic [IdxWidth-1:0]`

Dependent parameter, do **not** overwrite.
Type for defining the arbitration priority and arbitrated index signal.


## Ports

### `input  logic                clk_i`

Clock, positive edge triggered.

### `input  logic                rst_ni`

Asynchronous reset active low.

### `input  logic                clr_i`

Synchronous clear active high.

### `input  idx_t                rr_i`

External round-robin priority. Only used if `ExtPrio` is `1'b1.`

### `input  logic    [NumIn-1:0] req_i`

Input requests arbitration.

### `output logic    [NumIn-1:0] gnt_o`

Input request is granted.

### `input  data_t   [NumIn-1:0] data_i`

Input data for arbitration.

### `output logic                req_o`

Output request is valid.

### `input  logic                gnt_i`

Output request is granted.

### `output data_t               data_o`

Output data.

### `output idx_t                idx_o`

Index from which input the data came from.
