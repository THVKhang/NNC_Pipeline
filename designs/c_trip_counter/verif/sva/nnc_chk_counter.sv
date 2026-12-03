module nnc_chk_counter #(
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

  int unsigned fails_CHK_001 = 0;
  int unsigned hits_CHK_001 = 0;
  int unsigned fails_CHK_002 = 0;
  int unsigned hits_CHK_002 = 0;
  int unsigned fails_CHK_003 = 0;
  int unsigned hits_CHK_003 = 0;
  int unsigned fails_CHK_004 = 0;
  int unsigned hits_CHK_004 = 0;
  int unsigned fails_CHK_005 = 0;
  int unsigned hits_CHK_005 = 0;

  // CHK-001: last_o flags the last iteration (TC-T2-03)
  a_CHK_001: assert property (@(posedge clk_i) disable iff (!rst_ni) 1'b1 |-> (last_o == (q_o == bound_i)))
    else begin fails_CHK_001++; $display("NNC_FAIL CHK-001 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (1'b1)) hits_CHK_001 <= hits_CHK_001 + 1;

  // CHK-002: trip_o is en_i during the last iteration (TC-T2-04, TC-T1-01)
  a_CHK_002: assert property (@(posedge clk_i) disable iff (!rst_ni) 1'b1 |-> (trip_o == (en_i && last_o)))
    else begin fails_CHK_002++; $display("NNC_FAIL CHK-002 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (1'b1)) hits_CHK_002 <= hits_CHK_002 + 1;

  // CHK-003: Counter resets to 0 after a trip (TC-T2-05, TC-T1-01)
  a_CHK_003: assert property (@(posedge clk_i) disable iff (!rst_ni) (!clr_i && trip_o) |=> (q_o == '0))
    else begin fails_CHK_003++; $display("NNC_FAIL CHK-003 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (!clr_i && trip_o)) hits_CHK_003 <= hits_CHK_003 + 1;

  // CHK-004: Step adds delta_i when not on the last iteration (TC-T2-02, TC-T2-01)
  a_CHK_004: assert property (@(posedge clk_i) disable iff (!rst_ni) (!clr_i && en_i && !last_o) |=> (q_o == Width'($past(q_o) + $past(delta_i))))
    else begin fails_CHK_004++; $display("NNC_FAIL CHK-004 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (!clr_i && en_i && !last_o)) hits_CHK_004 <= hits_CHK_004 + 1;

  // CHK-005: Counter holds when en_i is low (TC-T2-02)
  a_CHK_005: assert property (@(posedge clk_i) disable iff (!rst_ni) (!clr_i && !en_i) |=> ((q_o == $past(q_o)) && !$past(trip_o)))
    else begin fails_CHK_005++; $display("NNC_FAIL CHK-005 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (!clr_i && !en_i)) hits_CHK_005 <= hits_CHK_005 + 1;

  final begin
    $display("NNC_CHECK CHK-001 hits=%0d fails=%0d", hits_CHK_001, fails_CHK_001);
    $display("NNC_CHECK CHK-002 hits=%0d fails=%0d", hits_CHK_002, fails_CHK_002);
    $display("NNC_CHECK CHK-003 hits=%0d fails=%0d", hits_CHK_003, fails_CHK_003);
    $display("NNC_CHECK CHK-004 hits=%0d fails=%0d", hits_CHK_004, fails_CHK_004);
    $display("NNC_CHECK CHK-005 hits=%0d fails=%0d", hits_CHK_005, fails_CHK_005);
  end
endmodule
