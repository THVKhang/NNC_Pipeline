module nnc_cov #(
  parameter int STEPS_AT_ONCE = 1,
  parameter int CARRY_CHAIN = 4
) (
  input  logic                        clk,
  input  logic                        resetn,
  input  logic                        pcpi_valid,
  input  logic [31:0]                 pcpi_insn,
  input  logic [31:0]                 pcpi_rs1,
  input  logic [31:0]                 pcpi_rs2,
  input  logic                        pcpi_wr,
  input  logic [31:0]                 pcpi_rd,
  input  logic                        pcpi_wait,
  input  logic                        pcpi_ready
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
  int unsigned hits_COVP_019 = 0;
  int unsigned hits_COVP_020 = 0;
  int unsigned hits_COVP_021 = 0;
  int unsigned hits_COVP_022 = 0;
  int unsigned hits_COVP_023 = 0;
  int unsigned hits_COVP_024 = 0;
  int unsigned hits_COVP_025 = 0;
  int unsigned hits_COVP_026 = 0;
  int unsigned hits_COVP_027 = 0;
  int unsigned hits_COVP_028 = 0;
  int unsigned hits_COVP_029 = 0;
  int unsigned hits_COVP_030 = 0;
  int unsigned hits_COVP_031 = 0;

// Decode helpers
wire       is_mrow   = (pcpi_insn[6:0] == 7'b0110011) && (pcpi_insn[31:25] == 7'b0000001);
wire       is_mul_op = is_mrow && !pcpi_insn[14];
wire [1:0] mop       = pcpi_insn[13:12];
wire       done      = pcpi_valid && pcpi_ready;

// History helpers (cleared by DUT reset)
logic        prev_valid;
logic        prev_wait;
logic [7:0]  lat_cnt;
logic [7:0]  gap_cnt;
logic        have_last;
logic        last_was_mul;
logic [1:0]  last_op;
logic [31:0] last_rs1;
logic [31:0] last_rs2;
logic        first_after_reset;

always_ff @(posedge clk) begin
  if (!resetn) begin
    prev_valid <= 1'b0;
    prev_wait <= 1'b0;
    lat_cnt <= 8'd0;
    gap_cnt <= 8'd255;
    have_last <= 1'b0;
    last_was_mul <= 1'b0;
    last_op <= 2'd0;
    last_rs1 <= 32'd0;
    last_rs2 <= 32'd0;
    first_after_reset <= 1'b1;
  end else begin
    prev_valid <= pcpi_valid;
    prev_wait <= pcpi_wait;
    if (!pcpi_valid || done) lat_cnt <= 8'd0;
    else if (lat_cnt != 8'd255) lat_cnt <= lat_cnt + 8'd1;
    if (done) gap_cnt <= 8'd0;
    else if (gap_cnt != 8'd255) gap_cnt <= gap_cnt + 8'd1;
    if (done) begin
      have_last <= 1'b1;
      last_was_mul <= is_mul_op;
      last_op <= mop;
      last_rs1 <= pcpi_rs1;
      last_rs2 <= pcpi_rs2;
      first_after_reset <= 1'b0;
    end
  end
end

// Reset-abort tracking (intentionally survives reset)
logic busy_q = 1'b0;
logic aborted = 1'b0;
always_ff @(posedge clk) begin
  busy_q <= resetn && pcpi_valid && pcpi_wait && !pcpi_ready;
  if (!resetn && busy_q) aborted <= 1'b1;
  else if (resetn && done) aborted <= 1'b0;
end

// COVP-001: MUL completed
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0)) hits_COVP_001 <= hits_COVP_001 + 1;
// COVP-002: MULH completed
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd1)) hits_COVP_002 <= hits_COVP_002 + 1;
// COVP-003: MULHSU completed
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd2)) hits_COVP_003 <= hits_COVP_003 + 1;
// COVP-004: MULHU completed
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd3)) hits_COVP_004 <= hits_COVP_004 + 1;
// COVP-005: DIV/REM-class instruction presented (near-miss decode)
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && is_mrow && pcpi_insn[14])) hits_COVP_005 <= hits_COVP_005 + 1;
// COVP-006: Base R-type ALU instruction presented
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && pcpi_insn[6:0] == 7'b0110011 && pcpi_insn[31:25] != 7'b0000001)) hits_COVP_006 <= hits_COVP_006 + 1;
// COVP-007: Non-R-type opcode presented
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && pcpi_insn[6:0] != 7'b0110011)) hits_COVP_007 <= hits_COVP_007 + 1;
// COVP-008: Non-multiply instruction held valid long (host timeout window)
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && !is_mul_op && lat_cnt >= 8'd8)) hits_COVP_008 <= hits_COVP_008 + 1;
// COVP-009: pcpi_wait raised early for a multiply
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && is_mul_op && pcpi_wait && !prev_wait && lat_cnt <= 8'd2)) hits_COVP_009 <= hits_COVP_009 + 1;
// COVP-010: pcpi_wait held up to completion
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && prev_wait)) hits_COVP_010 <= hits_COVP_010 + 1;
// COVP-011: Multi-cycle multiply (latency >= 8 cycles)
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && lat_cnt >= 8'd8)) hits_COVP_011 <= hits_COVP_011 + 1;
// COVP-012: Zero operand on completion
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && (pcpi_rs1 == 32'd0 || pcpi_rs2 == 32'd0))) hits_COVP_012 <= hits_COVP_012 + 1;
// COVP-013: MULH most-negative squared
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd1 && pcpi_rs1 == 32'h80000000 && pcpi_rs2 == 32'h80000000)) hits_COVP_013 <= hits_COVP_013 + 1;
// COVP-014: MULH mixed signs
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd1 && (pcpi_rs1[31] != pcpi_rs2[31]) && pcpi_rs1 != 32'd0 && pcpi_rs2 != 32'd0)) hits_COVP_014 <= hits_COVP_014 + 1;
// COVP-015: MULH both negative
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd1 && pcpi_rs1[31] && pcpi_rs2[31])) hits_COVP_015 <= hits_COVP_015 + 1;
// COVP-016: MULHSU negative rs1 with large unsigned rs2
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd2 && pcpi_rs1[31] && pcpi_rs2[31])) hits_COVP_016 <= hits_COVP_016 + 1;
// COVP-017: MULHSU positive rs1 with large unsigned rs2
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd2 && !pcpi_rs1[31] && pcpi_rs1 != 32'd0 && pcpi_rs2[31])) hits_COVP_017 <= hits_COVP_017 + 1;
// COVP-018: MULHU all-ones operands
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd3 && pcpi_rs1 == 32'hFFFFFFFF && pcpi_rs2 == 32'hFFFFFFFF)) hits_COVP_018 <= hits_COVP_018 + 1;
// COVP-019: MUL with both operands negative
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && pcpi_rs1[31] && pcpi_rs2[31])) hits_COVP_019 <= hits_COVP_019 + 1;
// COVP-020: MUL with overflowing product
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && pcpi_rs1[31:16] != 16'd0 && pcpi_rs2[31:16] != 16'd0)) hits_COVP_020 <= hits_COVP_020 + 1;
// COVP-021: Upper-half result all ones
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && (mop == 2'd1 || mop == 2'd2) && pcpi_rd == 32'hFFFFFFFF)) hits_COVP_021 <= hits_COVP_021 + 1;
// COVP-022: Upper-half result zero with non-zero operands
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop != 2'd0 && pcpi_rd == 32'd0 && pcpi_rs1 != 32'd0 && pcpi_rs2 != 32'd0)) hits_COVP_022 <= hits_COVP_022 + 1;
// COVP-023: Fusable sequence MULH then MUL
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && have_last && last_was_mul && last_op == 2'd1 && last_rs1 == pcpi_rs1 && last_rs2 == pcpi_rs2)) hits_COVP_023 <= hits_COVP_023 + 1;
// COVP-024: Fusable sequence MULHSU then MUL
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && have_last && last_was_mul && last_op == 2'd2 && last_rs1 == pcpi_rs1 && last_rs2 == pcpi_rs2)) hits_COVP_024 <= hits_COVP_024 + 1;
// COVP-025: Fusable sequence MULHU then MUL
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && have_last && last_was_mul && last_op == 2'd3 && last_rs1 == pcpi_rs1 && last_rs2 == pcpi_rs2)) hits_COVP_025 <= hits_COVP_025 + 1;
// COVP-026: High-half then MUL on different operands
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && mop == 2'd0 && have_last && last_was_mul && last_op != 2'd0 && (last_rs1 != pcpi_rs1 || last_rs2 != pcpi_rs2))) hits_COVP_026 <= hits_COVP_026 + 1;
// COVP-027: Back-to-back multiply start
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && !prev_valid && is_mul_op && have_last && gap_cnt <= 8'd1)) hits_COVP_027 <= hits_COVP_027 + 1;
// COVP-028: Multiply start after long idle
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && !prev_valid && is_mul_op && have_last && gap_cnt >= 8'd7)) hits_COVP_028 <= hits_COVP_028 + 1;
// COVP-029: Non-multiply right after a multiply completion
always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && !prev_valid && !is_mul_op && have_last && last_was_mul && gap_cnt <= 8'd1)) hits_COVP_029 <= hits_COVP_029 + 1;
// COVP-030: First multiply after reset completes
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && first_after_reset)) hits_COVP_030 <= hits_COVP_030 + 1;
// COVP-031: Recovery after reset during an in-flight multiply
always_ff @(posedge clk) if (!(!resetn) && (done && is_mul_op && aborted)) hits_COVP_031 <= hits_COVP_031 + 1;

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
    $display("NNC_COVER COVP-019 hits=%0d", hits_COVP_019);
    $display("NNC_COVER COVP-020 hits=%0d", hits_COVP_020);
    $display("NNC_COVER COVP-021 hits=%0d", hits_COVP_021);
    $display("NNC_COVER COVP-022 hits=%0d", hits_COVP_022);
    $display("NNC_COVER COVP-023 hits=%0d", hits_COVP_023);
    $display("NNC_COVER COVP-024 hits=%0d", hits_COVP_024);
    $display("NNC_COVER COVP-025 hits=%0d", hits_COVP_025);
    $display("NNC_COVER COVP-026 hits=%0d", hits_COVP_026);
    $display("NNC_COVER COVP-027 hits=%0d", hits_COVP_027);
    $display("NNC_COVER COVP-028 hits=%0d", hits_COVP_028);
    $display("NNC_COVER COVP-029 hits=%0d", hits_COVP_029);
    $display("NNC_COVER COVP-030 hits=%0d", hits_COVP_030);
    $display("NNC_COVER COVP-031 hits=%0d", hits_COVP_031);
  end
endmodule
