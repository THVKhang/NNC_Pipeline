module nnc_chk_lzc #(
  parameter int Width = 2
) (
  input  logic                        nnc_clk,
  input  logic [1:0]                  in_i,
  input  logic                        cnt_o,
  input  logic                        empty_o
);

  int unsigned fails_CHK_001 = 0;
  int unsigned hits_CHK_001 = 0;
  int unsigned fails_CHK_002 = 0;
  int unsigned hits_CHK_002 = 0;
  int unsigned fails_CHK_003 = 0;
  int unsigned hits_CHK_003 = 0;
  int unsigned fails_CHK_004 = 0;
  int unsigned hits_CHK_004 = 0;

  // CHK-001: Leading-zero count for non-zero input (LZ-T1.1-02)
  a_CHK_001: assert property (@(posedge nnc_clk) disable iff (1'b0) (in_i != 2'b00) |-> (cnt_o == (in_i[1] ? 1'b0 : 1'b1)))
    else begin fails_CHK_001++; $display("NNC_FAIL CHK-001 @%0t", $time); end
  always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i != 2'b00)) hits_CHK_001 <= hits_CHK_001 + 1;

  // CHK-002: empty_o asserted for all-zero input (LZ-T1.1-03)
  a_CHK_002: assert property (@(posedge nnc_clk) disable iff (1'b0) (in_i == 2'b00) |-> (empty_o == 1'b1))
    else begin fails_CHK_002++; $display("NNC_FAIL CHK-002 @%0t", $time); end
  always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b00)) hits_CHK_002 <= hits_CHK_002 + 1;

  // CHK-003: cnt_o = Width-1 for all-zero input (LZ-T1.1-04)
  a_CHK_003: assert property (@(posedge nnc_clk) disable iff (1'b0) (in_i == 2'b00) |-> (cnt_o == 1'b1))
    else begin fails_CHK_003++; $display("NNC_FAIL CHK-003 @%0t", $time); end
  always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b00)) hits_CHK_003 <= hits_CHK_003 + 1;

  // CHK-004: empty_o deasserted for non-zero input (LZ-T1.1-05)
  a_CHK_004: assert property (@(posedge nnc_clk) disable iff (1'b0) (in_i != 2'b00) |-> (empty_o == 1'b0))
    else begin fails_CHK_004++; $display("NNC_FAIL CHK-004 @%0t", $time); end
  always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i != 2'b00)) hits_CHK_004 <= hits_CHK_004 + 1;

  final begin
    $display("NNC_CHECK CHK-001 hits=%0d fails=%0d", hits_CHK_001, fails_CHK_001);
    $display("NNC_CHECK CHK-002 hits=%0d fails=%0d", hits_CHK_002, fails_CHK_002);
    $display("NNC_CHECK CHK-003 hits=%0d fails=%0d", hits_CHK_003, fails_CHK_003);
    $display("NNC_CHECK CHK-004 hits=%0d fails=%0d", hits_CHK_004, fails_CHK_004);
  end
endmodule
