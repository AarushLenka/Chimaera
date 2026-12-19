// Execute an external host and peer script. No hierarchy below the I/O pads.
`timescale 1ns/1ps
`default_nettype none
module pins_tb;
  reg clk = 0, rst_n;
  reg [7:0] ui, peer, pulled_up;
  wire [7:0] uo, value, oe;
  // A one on an open-drain peer means released. Sample before the active edge.
  wire [7:0] bus = peer & ~(pulled_up & oe & ~value);

  tt_um_chimaera chip(.clk(clk), .rst_n(rst_n), .ena(1'b1), .ui_in(ui),
      .uo_out(uo), .uio_in(bus), .uio_out(value), .uio_oe(oe));

  integer stimulus, trace, fields;
  reg [7:0] sampled;
  initial begin
    stimulus = $fopen("pins.in", "r");
    trace = $fopen("pins.out", "w");
    if (!stimulus || !trace) $fatal(1, "missing pin stream");
    while (!$feof(stimulus)) begin
      fields = $fscanf(stimulus, "%h %h %h %h\n", rst_n, ui, peer, pulled_up);
      if (fields != 4) $fatal(1, "malformed pin stream");
      #9 sampled = bus;
      #1 clk = 1;
      #1 $fdisplay(trace, "%02x %02x %02x %02x %02x", ui, sampled, uo, value, oe);
      #9 clk = 0;
    end
    $fclose(trace);
    $finish;
  end
endmodule
`default_nettype wire
