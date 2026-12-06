// latency_engine_tb.v -- runs rtl/latency_engine.v once and prints its 23 result fields (see latency_engine.v).
// Run by rtl/validate_latency_test.py. +gaps: random idle clocks; +control: one extra register behind the classifier.
// -DDUT=<module> replaces the classifier under test; -DNSIM=<n> sets the number of points.
`timescale 1ns/1ps
`ifndef NSIM
`define NSIM 131072
`endif
module tb;
  reg clk = 0, rst_n = 0, start = 0, gaps = 0, control = 0;
  always #5 clk = ~clk;
  wire running, done;
  wire [735:0] rec;
  integer i;
  latency_engine #(.N(`NSIM)) dut (.clk(clk), .rst_n(rst_n), .start(start), .gaps(gaps), .control(control),
                                   .running(running), .done(done), .rec(rec));
  initial begin
    if ($test$plusargs("gaps")) gaps = 1;
    if ($test$plusargs("control")) control = 1;
    repeat (5) @(posedge clk); rst_n = 1; repeat (3) @(posedge clk);
    @(posedge clk) start <= 1; @(posedge clk) start <= 0;
    wait (done);
    $write("RESULT");
    for (i = 0; i < 23; i = i + 1) $write(" %0d", rec[32*i +: 32]);
    $write("\n");
    $finish;
  end
  initial begin #2000000000; $display("TIMEOUT"); $finish; end
endmodule
