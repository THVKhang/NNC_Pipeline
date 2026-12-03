// Contract shell: interface of the verification contract with no behaviour.
// Compile checks only; a run against it proves nothing about the DUT.
module cc_trip_counter #(
  parameter int Width = 4
) (
  input  logic                        clk_i,
  input  logic                        rst_ni,
  input  logic                        clr_i,
  input  logic                        en_i,
  input  logic [3:0]                  delta_i,
  input  logic [3:0]                  bound_i,
  output logic [3:0]                  q_o,
  output logic                        last_o,
  output logic                        trip_o
);
  assign q_o = '0;
  assign last_o = '0;
  assign trip_o = '0;
endmodule
