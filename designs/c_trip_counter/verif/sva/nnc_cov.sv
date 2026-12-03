module nnc_cov #(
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

// helper registers (DUT reset)
logic       h_valid;
logic       h_prev_trip;
logic       h_prev_clr;
logic [1:0] h_trip_cnt;
logic [2:0] h_gap_len;
logic [4:0] h_steps;
logic       h_loop_gap;

always_ff @(posedge clk_i or negedge rst_ni) begin
  if (!rst_ni) begin
    h_valid     <= 1'b0;
    h_prev_trip <= 1'b0;
    h_prev_clr  <= 1'b0;
    h_trip_cnt  <= 2'd0;
    h_gap_len   <= 3'd0;
    h_steps     <= 5'd0;
    h_loop_gap  <= 1'b0;
  end else begin
    h_valid     <= 1'b1;
    h_prev_trip <= trip_o;
    h_prev_clr  <= clr_i;
    if (clr_i) begin
      h_steps    <= 5'd0;
      h_loop_gap <= 1'b0;
      h_trip_cnt <= 2'd0;
    end else if (trip_o) begin
      h_steps    <= 5'd0;
      h_loop_gap <= 1'b0;
      if (h_trip_cnt != 2'd3) h_trip_cnt <= h_trip_cnt + 2'd1;
    end else if (en_i) begin
      if (h_steps != 5'd31) h_steps <= h_steps + 5'd1;
    end else begin
      h_loop_gap <= 1'b1;
    end
    if (en_i) h_gap_len <= 3'd0;
    else if (h_gap_len != 3'd7) h_gap_len <= h_gap_len + 3'd1;
  end
end

// helper registers that observe reset (clock only)
logic       h_prev_rst_n = 1'b0;
logic [3:0] h_q_before_rst = 4'd0;
logic       h_last_before_rst = 1'b0;

always_ff @(posedge clk_i) begin
  h_prev_rst_n <= rst_ni;
  if (rst_ni) begin
    h_q_before_rst    <= q_o;
    h_last_before_rst <= last_o;
  end
end

// COVP-001: Normal step (not last iteration)
always_ff @(posedge clk_i) if (!(!rst_ni) && (en_i && !clr_i && !last_o)) hits_COVP_001 <= hits_COVP_001 + 1;
// COVP-002: Trip on last iteration
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i)) hits_COVP_002 <= hits_COVP_002 + 1;
// COVP-003: Hold while en_i low
always_ff @(posedge clk_i) if (!(!rst_ni) && (!en_i && !clr_i && (q_o != 4'd0) && !last_o)) hits_COVP_003 <= hits_COVP_003 + 1;
// COVP-004: Waiting on last iteration without step
always_ff @(posedge clk_i) if (!(!rst_ni) && (last_o && !en_i)) hits_COVP_004 <= hits_COVP_004 + 1;
// COVP-005: q_o back to 0 after trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (h_valid && h_prev_trip && !h_prev_clr && (q_o == 4'd0))) hits_COVP_005 <= hits_COVP_005 + 1;
// COVP-006: Clear while counter is non-zero
always_ff @(posedge clk_i) if (!(!rst_ni) && (clr_i && (q_o != 4'd0))) hits_COVP_006 <= hits_COVP_006 + 1;
// COVP-007: Clear together with en_i in a non-last iteration
always_ff @(posedge clk_i) if (!(!rst_ni) && (clr_i && en_i && !last_o)) hits_COVP_007 <= hits_COVP_007 + 1;
// COVP-008: Clear together with trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (clr_i && trip_o)) hits_COVP_008 <= hits_COVP_008 + 1;
// COVP-009: q_o is 0 after a clear
always_ff @(posedge clk_i) if (!(!rst_ni) && (h_valid && h_prev_clr && (q_o == 4'd0))) hits_COVP_009 <= hits_COVP_009 + 1;
// COVP-010: Step from first iteration (q_o=0)
always_ff @(posedge clk_i) if (!(!rst_ni) && (en_i && !clr_i && !last_o && (q_o == 4'd0))) hits_COVP_010 <= hits_COVP_010 + 1;
// COVP-011: Step lands exactly on bound
always_ff @(posedge clk_i) if (!(!rst_ni) && (en_i && !clr_i && !last_o && (({1'b0, q_o} + {1'b0, delta_i}) == {1'b0, bound_i}))) hits_COVP_011 <= hits_COVP_011 + 1;
// COVP-012: Minimum increment delta_i=1 step
always_ff @(posedge clk_i) if (!(!rst_ni) && (en_i && !clr_i && !last_o && (delta_i == 4'd1))) hits_COVP_012 <= hits_COVP_012 + 1;
// COVP-013: Maximum bound_i=15 trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (bound_i == 4'd15))) hits_COVP_013 <= hits_COVP_013 + 1;
// COVP-014: Bound 0 (single iteration loop) trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (bound_i == 4'd0))) hits_COVP_014 <= hits_COVP_014 + 1;
// COVP-015: Loop length N=1
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (h_steps == 5'd0))) hits_COVP_015 <= hits_COVP_015 + 1;
// COVP-016: Loop length N=2
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (h_steps == 5'd1))) hits_COVP_016 <= hits_COVP_016 + 1;
// COVP-017: Typical loop length N=3..8
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (h_steps >= 5'd2) && (h_steps <= 5'd7))) hits_COVP_017 <= hits_COVP_017 + 1;
// COVP-018: Maximum loop length N=16
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (h_steps == 5'd15) && (delta_i == 4'd1) && (bound_i == 4'd15))) hits_COVP_018 <= hits_COVP_018 + 1;
// COVP-019: Cross incr=2 x N=8
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (delta_i == 4'd2) && (bound_i == 4'd14) && (h_steps == 5'd7))) hits_COVP_019 <= hits_COVP_019 + 1;
// COVP-020: Cross incr=3 x N=6
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (delta_i == 4'd3) && (bound_i == 4'd15) && (h_steps == 5'd5))) hits_COVP_020 <= hits_COVP_020 + 1;
// COVP-021: Cross incr=5 x N=4
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (delta_i == 4'd5) && (bound_i == 4'd15) && (h_steps == 5'd3))) hits_COVP_021 <= hits_COVP_021 + 1;
// COVP-022: Cross maximum incr=15 x N=2
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (delta_i == 4'd15) && (bound_i == 4'd15) && (h_steps == 5'd1))) hits_COVP_022 <= hits_COVP_022 + 1;
// COVP-023: Loop with en_i always high ends in trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && !h_loop_gap && (h_steps >= 5'd2))) hits_COVP_023 <= hits_COVP_023 + 1;
// COVP-024: Loop with en_i gaps ends in trip
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && h_loop_gap)) hits_COVP_024 <= hits_COVP_024 + 1;
// COVP-025: Several trips without reset
always_ff @(posedge clk_i) if (!(!rst_ni) && (trip_o && !clr_i && (h_trip_cnt >= 2'd2))) hits_COVP_025 <= hits_COVP_025 + 1;
// COVP-026: Step after long en_i gap (3+ cycles)
always_ff @(posedge clk_i) if (!(!rst_ni) && (en_i && !clr_i && (h_gap_len >= 3'd3))) hits_COVP_026 <= hits_COVP_026 + 1;
// COVP-027: Reset in the middle of a loop
always_ff @(posedge clk_i) if (!(!rst_ni) && (!h_prev_rst_n && (q_o == 4'd0) && (h_q_before_rst != 4'd0))) hits_COVP_027 <= hits_COVP_027 + 1;
// COVP-028: Reset during last iteration
always_ff @(posedge clk_i) if (!(!rst_ni) && (!h_prev_rst_n && h_last_before_rst && (h_q_before_rst != 4'd0))) hits_COVP_028 <= hits_COVP_028 + 1;
// COVP-029: Step right after reset release
always_ff @(posedge clk_i) if (!(!rst_ni) && (!h_prev_rst_n && en_i && !clr_i)) hits_COVP_029 <= hits_COVP_029 + 1;
// COVP-030: Back-to-back trips
always_ff @(posedge clk_i) if (!(!rst_ni) && (h_valid && trip_o && !clr_i && h_prev_trip && !h_prev_clr)) hits_COVP_030 <= hits_COVP_030 + 1;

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
  end
endmodule
