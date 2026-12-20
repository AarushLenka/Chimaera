// Interactive master. No hierarchy reads. Initial CS phase from system negedge.
`timescale 1ns/1ps
module external_host;
  reg clk=0, rst_n=0, cs=1, sclk=0, mosi=0;
  wire [7:0] uo, value, oe;
  wire [7:0] ui={3'b0,mosi,sclk,cs,2'b0};
  tt_um_chimaera dut(.clk(clk),.rst_n(rst_n),.ena(1'b1),.ui_in(ui),.uo_out(uo),
      .uio_in(8'b0),.uio_out(value),.uio_oe(oe));
  always #10 clk=~clk;

  reg [31:0] tx, rx;
  integer j, hi, lo, phase, bits, fields;
  initial begin
    repeat (8) @(negedge clk);
    #0.5 rst_n=1;
    #120;
    forever begin
      fields = $fscanf(32'h80000000,"%h %d %d %d %d",tx,hi,lo,phase,bits);
      if (fields != 5) $finish;
      @(negedge clk);
      #(phase);
      #0.5;
      cs=0;
      rx=0;
      #120;
      for (j=bits-1;j>=0;j=j-1) begin
        mosi=tx[j];
        #(lo);
        rx={rx[30:0],uo[0]};
        sclk=1;
        #(hi);
        sclk=0;
      end
      #120;
      cs=1;
      mosi=0;
      #120;
      $display("STATUS %08x %02x %02x",rx,oe,value & oe);
      $fflush();
    end
  end
endmodule
