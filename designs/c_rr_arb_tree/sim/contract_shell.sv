// Contract shell: interface of the verification contract with no behaviour.
// Compile checks only; a run against it proves nothing about the DUT.
module cc_rr_arb_tree #(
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
  output logic [63:0]                 gnt_o,
  input  logic [2047:0]               data_i,
  output logic                        req_o,
  input  logic                        gnt_i,
  output logic [31:0]                 data_o,
  output logic [5:0]                  idx_o
);
  assign gnt_o = '0;
  assign req_o = '0;
  assign data_o = '0;
  assign idx_o = '0;
endmodule
