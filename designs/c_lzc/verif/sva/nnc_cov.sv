module nnc_cov #(
  parameter int Width = 2
) (
  input  logic                        nnc_clk,
  input  logic [1:0]                  in_i,
  input  logic                        cnt_o,
  input  logic                        empty_o
);

  int unsigned hits_COVP_001 = 0;
  int unsigned hits_COVP_002 = 0;
  int unsigned hits_COVP_003 = 0;
  int unsigned hits_COVP_004 = 0;
  int unsigned hits_COVP_005 = 0;
  int unsigned hits_COVP_006 = 0;
  int unsigned hits_COVP_007 = 0;
  int unsigned hits_COVP_008 = 0;
  int unsigned hits_COVP_009 = 0;
  int unsigned hits_COVP_010 = 0;
  int unsigned hits_COVP_011 = 0;
  int unsigned hits_COVP_012 = 0;
  int unsigned hits_COVP_013 = 0;
  int unsigned hits_COVP_014 = 0;
  int unsigned hits_COVP_015 = 0;
  int unsigned hits_COVP_016 = 0;
  int unsigned hits_COVP_017 = 0;
  int unsigned hits_COVP_018 = 0;

// Helper history registers (design has no reset; free-running on nnc_clk)
logic [1:0] prev_in = 2'b00;
logic       prev_valid = 1'b0;
logic [3:0] seen = 4'b0000;
logic [3:0] seen_now;
assign seen_now = seen | (4'b0001 << in_i);
always_ff @(posedge nnc_clk) begin
  prev_in    <= in_i;
  prev_valid <= 1'b1;
  seen       <= seen_now;
end

// COVP-001: All-zero input driven
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b00)) hits_COVP_001 <= hits_COVP_001 + 1;
// COVP-002: Input 2'b01 driven (one leading zero)
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b01)) hits_COVP_002 <= hits_COVP_002 + 1;
// COVP-003: Input 2'b10 driven (MSB only set)
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b10)) hits_COVP_003 <= hits_COVP_003 + 1;
// COVP-004: Input 2'b11 driven (all ones)
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b11)) hits_COVP_004 <= hits_COVP_004 + 1;
// COVP-005: Empty response class: empty_o=1 with cnt_o=1
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b00 && empty_o == 1'b1 && cnt_o == 1'b1)) hits_COVP_005 <= hits_COVP_005 + 1;
// COVP-006: Non-empty response with zero leading zeros
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i[1] == 1'b1 && empty_o == 1'b0 && cnt_o == 1'b0)) hits_COVP_006 <= hits_COVP_006 + 1;
// COVP-007: Non-empty response with maximum leading zeros
always_ff @(posedge nnc_clk) if (!(1'b0) && (in_i == 2'b01 && empty_o == 1'b0 && cnt_o == 1'b1)) hits_COVP_007 <= hits_COVP_007 + 1;
// COVP-008: Cross: same cnt_o=1 with empty and non-empty inputs seen
always_ff @(posedge nnc_clk) if (!(1'b0) && (cnt_o == 1'b1 && seen_now[0] && seen_now[1])) hits_COVP_008 <= hits_COVP_008 + 1;
// COVP-009: Transition from empty to non-empty input
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b00 && in_i != 2'b00)) hits_COVP_009 <= hits_COVP_009 + 1;
// COVP-010: Transition from non-empty to empty input
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in != 2'b00 && in_i == 2'b00)) hits_COVP_010 <= hits_COVP_010 + 1;
// COVP-011: Transition 2'b00 to 2'b01 (cnt_o stays 1, empty_o falls)
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b00 && in_i == 2'b01)) hits_COVP_011 <= hits_COVP_011 + 1;
// COVP-012: Transition 2'b01 to 2'b10 (cnt_o 1 to 0)
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b01 && in_i == 2'b10)) hits_COVP_012 <= hits_COVP_012 + 1;
// COVP-013: Transition 2'b10 to 2'b01 (cnt_o 0 to 1)
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b10 && in_i == 2'b01)) hits_COVP_013 <= hits_COVP_013 + 1;
// COVP-014: Transition 2'b11 to 2'b00 (all bits fall at once)
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b11 && in_i == 2'b00)) hits_COVP_014 <= hits_COVP_014 + 1;
// COVP-015: LSB toggle under set MSB (cnt_o unchanged at 0)
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in[1] && in_i[1] && (prev_in[0] != in_i[0]))) hits_COVP_015 <= hits_COVP_015 + 1;
// COVP-016: All-zero input held for consecutive samples
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && prev_in == 2'b00 && in_i == 2'b00)) hits_COVP_016 <= hits_COVP_016 + 1;
// COVP-017: Non-zero input held unchanged for consecutive samples
always_ff @(posedge nnc_clk) if (!(1'b0) && (prev_valid && in_i != 2'b00 && in_i == prev_in)) hits_COVP_017 <= hits_COVP_017 + 1;
// COVP-018: Exhaustive sweep complete
always_ff @(posedge nnc_clk) if (!(1'b0) && (seen_now == 4'b1111)) hits_COVP_018 <= hits_COVP_018 + 1;

  final begin
    $display("NNC_COVER COVP-001 hits=%0d", hits_COVP_001);
    $display("NNC_COVER COVP-002 hits=%0d", hits_COVP_002);
    $display("NNC_COVER COVP-003 hits=%0d", hits_COVP_003);
    $display("NNC_COVER COVP-004 hits=%0d", hits_COVP_004);
    $display("NNC_COVER COVP-005 hits=%0d", hits_COVP_005);
    $display("NNC_COVER COVP-006 hits=%0d", hits_COVP_006);
    $display("NNC_COVER COVP-007 hits=%0d", hits_COVP_007);
    $display("NNC_COVER COVP-008 hits=%0d", hits_COVP_008);
    $display("NNC_COVER COVP-009 hits=%0d", hits_COVP_009);
    $display("NNC_COVER COVP-010 hits=%0d", hits_COVP_010);
    $display("NNC_COVER COVP-011 hits=%0d", hits_COVP_011);
    $display("NNC_COVER COVP-012 hits=%0d", hits_COVP_012);
    $display("NNC_COVER COVP-013 hits=%0d", hits_COVP_013);
    $display("NNC_COVER COVP-014 hits=%0d", hits_COVP_014);
    $display("NNC_COVER COVP-015 hits=%0d", hits_COVP_015);
    $display("NNC_COVER COVP-016 hits=%0d", hits_COVP_016);
    $display("NNC_COVER COVP-017 hits=%0d", hits_COVP_017);
    $display("NNC_COVER COVP-018 hits=%0d", hits_COVP_018);
  end
endmodule
