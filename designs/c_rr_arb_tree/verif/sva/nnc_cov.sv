module nnc_cov #(
  parameter int NumIn = 64,
  parameter int DataWidth = 32,
  parameter int ExtPrio = 0,
  parameter int AxiVldRdy = 0,
  parameter int LockIn = 0,
  parameter int FairArb = 1
) (
  input  logic                        clk_i,
  input  logic                        rst_ni,
  input  logic                        clr_i,
  input  logic [5:0]                  rr_i,
  input  logic [63:0]                 req_i,
  input  logic [63:0]                 gnt_o,
  input  logic [2047:0]               data_i,
  input  logic                        req_o,
  input  logic                        gnt_i,
  input  logic [31:0]                 data_o,
  input  logic [5:0]                  idx_o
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

// helper signals
logic hs_w;
assign hs_w = req_o && gnt_i;
logic [6:0] nreq_w;
assign nreq_w = 7'($countones(req_i));

logic       prev_hs_q;
logic [5:0] prev_idx_q;
logic       prev_full_q;
logic [5:0] prev_rr_q;
logic       prev_clr_q;
logic [3:0] bp_cnt_q;

always_ff @(posedge clk_i or negedge rst_ni) begin
  if (!rst_ni) begin
    prev_hs_q   <= 1'b0;
    prev_idx_q  <= 6'd0;
    prev_full_q <= 1'b0;
    prev_rr_q   <= 6'd0;
    prev_clr_q  <= 1'b0;
    bp_cnt_q    <= 4'd0;
  end else begin
    prev_hs_q   <= hs_w;
    prev_idx_q  <= idx_o;
    prev_full_q <= &req_i;
    prev_rr_q   <= rr_i;
    prev_clr_q  <= clr_i;
    if (req_o && !gnt_i) begin
      if (bp_cnt_q != 4'hF) bp_cnt_q <= bp_cnt_q + 4'd1;
    end else begin
      bp_cnt_q <= 4'd0;
    end
  end
end

// history of reset itself (intentionally not reset)
logic prev_rst_n_q = 1'b0;
logic prev_req_nz_q = 1'b0;
always_ff @(posedge clk_i) begin
  prev_rst_n_q  <= rst_ni;
  prev_req_nz_q <= |req_i;
end

// per-input wait counters: handshakes to others while request held
logic [6:0] wait_q [64];
always_ff @(posedge clk_i or negedge rst_ni) begin
  if (!rst_ni) begin
    for (int k = 0; k < 64; k++) wait_q[k] <= 7'd0;
  end else begin
    for (int k = 0; k < 64; k++) begin
      if (!req_i[k] || gnt_o[k] || clr_i) wait_q[k] <= 7'd0;
      else if (hs_w && (wait_q[k] != 7'h7F)) wait_q[k] <= wait_q[k] + 7'd1;
    end
  end
end

// COVP-001: Idle: no input requests
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_i == 64'd0)) hits_COVP_001 <= hits_COVP_001 + 1;
// COVP-002: Single requester handshake
always_ff @(posedge clk_i) if (!(!rst_ni) && (nreq_w == 7'd1 && hs_w)) hits_COVP_002 <= hits_COVP_002 + 1;
// COVP-003: Partial load handshake
always_ff @(posedge clk_i) if (!(!rst_ni) && (nreq_w >= 7'd2 && nreq_w <= 7'd63 && hs_w)) hits_COVP_003 <= hits_COVP_003 + 1;
// COVP-004: Full load handshake
always_ff @(posedge clk_i) if (!(!rst_ni) && ((&req_i) && hs_w)) hits_COVP_004 <= hits_COVP_004 + 1;
// COVP-005: Downstream back-pressure
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_o && !gnt_i)) hits_COVP_005 <= hits_COVP_005 + 1;
// COVP-006: Back-pressure for 3 or more cycles
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_o && !gnt_i && bp_cnt_q >= 4'd2)) hits_COVP_006 <= hits_COVP_006 + 1;
// COVP-007: Downstream ready with nothing to send
always_ff @(posedge clk_i) if (!(!rst_ni) && (gnt_i && !req_o)) hits_COVP_007 <= hits_COVP_007 + 1;
// COVP-008: Grant to lowest index 0
always_ff @(posedge clk_i) if (!(!rst_ni) && (hs_w && idx_o == 6'd0)) hits_COVP_008 <= hits_COVP_008 + 1;
// COVP-009: Grant to highest index 63
always_ff @(posedge clk_i) if (!(!rst_ni) && (hs_w && idx_o == 6'd63)) hits_COVP_009 <= hits_COVP_009 + 1;
// COVP-010: Full-load rotation step by one
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_hs_q && prev_full_q && hs_w && (&req_i) && idx_o == (prev_idx_q + 6'd1))) hits_COVP_010 <= hits_COVP_010 + 1;
// COVP-011: Full-load rotation wrap 63 to 0
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_hs_q && prev_full_q && hs_w && (&req_i) && prev_idx_q == 6'd63 && idx_o == 6'd0)) hits_COVP_011 <= hits_COVP_011 + 1;
// COVP-012: Forward jump skipping non-requesters
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_hs_q && hs_w && !(&req_i) && ({1'b0, idx_o} > ({1'b0, prev_idx_q} + 7'd1)))) hits_COVP_012 <= hits_COVP_012 + 1;
// COVP-013: Wrap to a lower index under partial load
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_hs_q && hs_w && !(&req_i) && idx_o < prev_idx_q)) hits_COVP_013 <= hits_COVP_013 + 1;
// COVP-014: Same input granted back-to-back
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_hs_q && hs_w && idx_o == prev_idx_q)) hits_COVP_014 <= hits_COVP_014 + 1;
// COVP-015: Only extreme inputs 0 and 63 request
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_i == 64'h8000_0000_0000_0001 && hs_w)) hits_COVP_015 <= hits_COVP_015 + 1;
// COVP-016: Only input 63 requests
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_i == 64'h8000_0000_0000_0000 && hs_w)) hits_COVP_016 <= hits_COVP_016 + 1;
// COVP-017: Long-waiting request granted (>=32 handshakes)
always_ff @(posedge clk_i) if (!(!rst_ni) && (hs_w && wait_q[idx_o] >= 7'd32)) hits_COVP_017 <= hits_COVP_017 + 1;
// COVP-018: Starvation bound reached (63 handshakes waited)
always_ff @(posedge clk_i) if (!(!rst_ni) && (hs_w && wait_q[idx_o] == 7'd63)) hits_COVP_018 <= hits_COVP_018 + 1;
// COVP-019: Clear while requests pending
always_ff @(posedge clk_i) if (!(!rst_ni) && (clr_i && req_i != 64'd0)) hits_COVP_019 <= hits_COVP_019 + 1;
// COVP-020: Clear during a handshake
always_ff @(posedge clk_i) if (!(!rst_ni) && (clr_i && hs_w)) hits_COVP_020 <= hits_COVP_020 + 1;
// COVP-021: First handshake after clear
always_ff @(posedge clk_i) if (!(!rst_ni) && (prev_clr_q && !clr_i && hs_w)) hits_COVP_021 <= hits_COVP_021 + 1;
// COVP-022: Reset during activity then recovery
always_ff @(posedge clk_i) if (!(!rst_ni) && (!prev_rst_n_q && prev_req_nz_q)) hits_COVP_022 <= hits_COVP_022 + 1;
// COVP-023: Handshake right after reset release under full load
always_ff @(posedge clk_i) if (!(!rst_ni) && (!prev_rst_n_q && (&req_i) && hs_w)) hits_COVP_023 <= hits_COVP_023 + 1;
// COVP-024: rr_i changes while arbitrating
always_ff @(posedge clk_i) if (!(!rst_ni) && (rr_i != prev_rr_q && req_o)) hits_COVP_024 <= hits_COVP_024 + 1;
// COVP-025: rr_i at maximum value during handshake
always_ff @(posedge clk_i) if (!(!rst_ni) && (rr_i == 6'd63 && hs_w)) hits_COVP_025 <= hits_COVP_025 + 1;
// COVP-026: All-ones data forwarded
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_o && data_o == 32'hFFFF_FFFF)) hits_COVP_026 <= hits_COVP_026 + 1;
// COVP-027: Mux selects data different from input 0
always_ff @(posedge clk_i) if (!(!rst_ni) && (req_o && idx_o != 6'd0 && data_o != data_i[31:0])) hits_COVP_027 <= hits_COVP_027 + 1;
// COVP-028: Small subset alternates fairly
always_ff @(posedge clk_i) if (!(!rst_ni) && (nreq_w >= 7'd2 && nreq_w <= 7'd8 && prev_hs_q && hs_w && idx_o != prev_idx_q)) hits_COVP_028 <= hits_COVP_028 + 1;
// COVP-029: Back-pressure under full load
always_ff @(posedge clk_i) if (!(!rst_ni) && ((&req_i) && !gnt_i)) hits_COVP_029 <= hits_COVP_029 + 1;
// COVP-030: Handshake right after back-pressure
always_ff @(posedge clk_i) if (!(!rst_ni) && (hs_w && bp_cnt_q >= 4'd1)) hits_COVP_030 <= hits_COVP_030 + 1;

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
