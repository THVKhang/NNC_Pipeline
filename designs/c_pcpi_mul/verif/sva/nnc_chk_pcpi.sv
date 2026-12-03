module nnc_chk_pcpi #(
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

  int unsigned fails_CHK_001 = 0;
  int unsigned hits_CHK_001 = 0;
  int unsigned fails_CHK_002 = 0;
  int unsigned hits_CHK_002 = 0;

  // CHK-001: pcpi_wait held until pcpi_ready (PM-T1.1-09)
  a_CHK_001: assert property (@(posedge clk) disable iff (!resetn)
      (pcpi_valid && pcpi_wait && !pcpi_ready) |=> (pcpi_wait || pcpi_ready))
    else begin fails_CHK_001++; $display("NNC_FAIL CHK-001 @%0t", $time); end
  always_ff @(posedge clk) if (!(!resetn) && (pcpi_valid && pcpi_wait && !pcpi_ready)) hits_CHK_001 <= hits_CHK_001 + 1;

  // CHK-002: Multiply completion always writes a result (PM-T1.1-05, RVM-T1.1-01, RVM-T1.1-02, RVM-T1.1-03, RVM-T1.1-04)
  a_CHK_002: assert property (@(posedge clk) disable iff (!resetn)
      (pcpi_ready || pcpi_wr) |-> (pcpi_ready && pcpi_wr))
    else begin fails_CHK_002++; $display("NNC_FAIL CHK-002 @%0t", $time); end
  always_ff @(posedge clk) if (!(!resetn) && (pcpi_ready || pcpi_wr)) hits_CHK_002 <= hits_CHK_002 + 1;

  final begin
    $display("NNC_CHECK CHK-001 hits=%0d fails=%0d", hits_CHK_001, fails_CHK_001);
    $display("NNC_CHECK CHK-002 hits=%0d fails=%0d", hits_CHK_002, fails_CHK_002);
  end
endmodule
