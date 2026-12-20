// Independent elapsed-time scoreboard, including simultaneous fall and report.
`timescale 1ns/1ps
module width_tb;
  reg clk = 0, reset_n = 0, level = 0, previous = 0;
  reg [15:0] limit = 4;
  wire pulse, trigger;
  wire [7:0] count;
  wire [31:0] timestamp;
  integer observed = 0, elapsed = 0, ticks = 0, first = 0;
  chimaera_contract_monitor dut(
    .clk(clk), .rst_n(reset_n), .enabled(1'b1),
    .contract_config_0({96'd0,16'hb000,limit}), .contract_config_1(128'b0),
    .sync_inputs({7'd0,level}), .rise_edges({7'd0,level && !previous}),
    .fall_edges({7'd0,!level && previous}), .release_pulse(pulse),
    .trigger(trigger), .violation_count(count), .violation_timestamp(timestamp)
  );

  task tick(input bit high);
    reg expected;
    begin
      level = high;
      expected = (elapsed == limit);
      ticks = ticks + 1;
      if (expected) begin
        if (!observed) first = ticks;
        if (observed < 255) observed = observed + 1;
      end
      elapsed = high ? elapsed + 1 : 0;
      #5 clk = 1;
      #1;
      if (pulse !== expected || count !== observed || trigger !== (observed != 0) ||
          (observed && timestamp !== first))
        $fatal(1,"width report at %d, pulse %b count %d",ticks,pulse,count);
      #4 clk = 0;
      previous = level;
    end
  endtask

  task burst(input integer width);
    begin
      repeat (width) tick(1);
      tick(0);
    end
  endtask

  initial begin
    #5 clk = 1;
    #5 clk = 0;
    reset_n = 1;
    burst(3);
    burst(4);
    burst(5);
    limit = 65535;
    burst(65534);
    burst(65535);
    burst(65540);
    limit = 1;
    repeat (260) burst(1);
    $display("PASS: strict high width, reporting edge, sticky timestamp and saturation");
    $finish;
  end
endmodule
