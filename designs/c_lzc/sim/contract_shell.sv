// Contract shell: interface of the verification contract with no behaviour.
// Compile checks only; a run against it proves nothing about the DUT.
module cc_lzc #(
  parameter int Width = 2
) (
  input  logic                        nnc_clk,
  input  logic [1:0]                  in_i,
  output logic                        cnt_o,
  output logic                        empty_o
);
  assign cnt_o = '0;
  assign empty_o = '0;
endmodule
