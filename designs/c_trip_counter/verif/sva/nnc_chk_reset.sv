module nnc_chk_reset #(
  parameter int Width = 4
) (
  input  logic                        clk_i,
  input  logic                        rst_ni,
  input  logic                        clr_i,
  input  logic                        en_i,
  input  logic [3:0]                  delta_i,
  input  logic [3:0]                  bound_i,
  input  logic [3:0]                  q_o,
  input  logic                        last_o,
  input  logic                        trip_o
);

  int unsigned fails_CHK_006 = 0;
  int unsigned hits_CHK_006 = 0;

  // Helper: set while reset is asserted (asynchronously), cleared at the first
  // rising edge of clk_i after rst_ni goes to 1. So it is 1 exactly at the
  // first rising edge after reset is released.
  logic rst_seen_q = 1'b0;
  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) rst_seen_q <= 1'b1;
    else         rst_seen_q <= 1'b0;
  end

  // CHK-006: Reset starts the count at 0 (TC-T2-01)
  a_CHK_006: assert property (@(posedge clk_i) ((!rst_ni) || rst_seen_q) |-> (q_o == 4'd0))
    else begin fails_CHK_006++; $display("NNC_FAIL CHK-006 @%0t", $time); end
  always_ff @(posedge clk_i) if ((!rst_ni) || rst_seen_q) hits_CHK_006 <= hits_CHK_006 + 1;

  final begin
    $display("NNC_CHECK CHK-006 hits=%0d fails=%0d", hits_CHK_006, fails_CHK_006);
  end
endmodule
