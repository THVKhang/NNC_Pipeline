module nnc_chk_arb #(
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

  int unsigned fails_CHK_001 = 0;
  int unsigned hits_CHK_001 = 0;
  int unsigned fails_CHK_002 = 0;
  int unsigned hits_CHK_002 = 0;
  int unsigned fails_CHK_003 = 0;
  int unsigned hits_CHK_003 = 0;
  int unsigned fails_CHK_004 = 0;
  int unsigned hits_CHK_004 = 0;

  // ---------------------------------------------------------------------------
  // Helper logic for CHK-004 (starvation tracking per input)
  // ---------------------------------------------------------------------------
  logic [63:0] req_q;            // req_i sampled at the previous edge
  logic [63:0] trk_q;            // tracking a held request on input k
  logic [6:0]  cnt_q [NumIn];    // downstream grant edges seen since tracking started
  logic [63:0] due_w;            // input k reaches its 64th grant edge in this cycle
  logic        dn_hs_w;          // downstream handshake (req_o && gnt_i)

  assign dn_hs_w = req_o && gnt_i;

  always_comb begin
    for (int k = 0; k < NumIn; k++) begin
      due_w[k] = trk_q[k] && req_i[k] && !clr_i && dn_hs_w && (cnt_q[k] == 7'd63);
    end
  end

  always_ff @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      req_q <= '0;
      trk_q <= '0;
      for (int k = 0; k < NumIn; k++) cnt_q[k] <= '0;
    end else begin
      req_q <= req_i;
      for (int k = 0; k < NumIn; k++) begin
        if (clr_i) begin
          trk_q[k] <= 1'b0;
          cnt_q[k] <= '0;
        end else if (!trk_q[k]) begin
          if (req_i[k] && !req_q[k] && !gnt_o[k]) begin
            trk_q[k] <= 1'b1;
            cnt_q[k] <= '0;
          end
        end else begin
          if (!req_i[k] || gnt_o[k]) begin
            trk_q[k] <= 1'b0;
            cnt_q[k] <= '0;
          end else if (dn_hs_w && (cnt_q[k] != 7'd127)) begin
            cnt_q[k] <= cnt_q[k] + 7'd1;
          end
        end
      end
    end
  end

  // CHK-001: Granted index always points to an active requester (RR-T1.2-03, RR-T1.2-01)
  a_CHK_001: assert property (@(posedge clk_i) disable iff (!rst_ni)
      1'b1 |-> ((req_i != '0) ? (req_o && req_i[idx_o]) : !req_o))
    else begin fails_CHK_001++; $display("NNC_FAIL CHK-001 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (1'b1)) hits_CHK_001 <= hits_CHK_001 + 1;

  // CHK-002: Output data matches selected input (RR-T1.4.7-01)
  a_CHK_002: assert property (@(posedge clk_i) disable iff (!rst_ni)
      req_o |-> (data_o == data_i[idx_o*DataWidth +: DataWidth]))
    else begin fails_CHK_002++; $display("NNC_FAIL CHK-002 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (req_o)) hits_CHK_002 <= hits_CHK_002 + 1;

  // CHK-003: gnt_o is one-hot at idx_o only on downstream grant (RR-T1.2-03, RR-T1.4.7-01)
  a_CHK_003: assert property (@(posedge clk_i) disable iff (!rst_ni)
      1'b1 |-> ((req_o && gnt_i) ? (($countones(gnt_o) == 1) && gnt_o[idx_o]) : (gnt_o == '0)))
    else begin fails_CHK_003++; $display("NNC_FAIL CHK-003 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (1'b1)) hits_CHK_003 <= hits_CHK_003 + 1;

  // CHK-004: No starvation of a held request (RR-T1.1-01, RR-T1.3.7-01)
  a_CHK_004: assert property (@(posedge clk_i) disable iff (!rst_ni)
      (dn_hs_w && !clr_i && ((trk_q & req_i) != '0)) |-> ((due_w & ~gnt_o) == '0))
    else begin fails_CHK_004++; $display("NNC_FAIL CHK-004 @%0t", $time); end
  always_ff @(posedge clk_i) if (!(!rst_ni) && (dn_hs_w && !clr_i && ((trk_q & req_i) != '0))) hits_CHK_004 <= hits_CHK_004 + 1;

  final begin
    $display("NNC_CHECK CHK-001 hits=%0d fails=%0d", hits_CHK_001, fails_CHK_001);
    $display("NNC_CHECK CHK-002 hits=%0d fails=%0d", hits_CHK_002, fails_CHK_002);
    $display("NNC_CHECK CHK-003 hits=%0d fails=%0d", hits_CHK_003, fails_CHK_003);
    $display("NNC_CHECK CHK-004 hits=%0d fails=%0d", hits_CHK_004, fails_CHK_004);
  end
endmodule
