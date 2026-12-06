// latency_test_top_tb.v -- latency_test_top.v at the serial-port level: 'P', then 'T' with mode 0, and the 93 reply bytes are
// printed as hex. Run by rtl/validate_latency_test.py (small N and a fast serial clock so that it finishes quickly).
`timescale 1ns/1ps
`ifndef NSIM
`define NSIM 131072
`endif
module tb;
  localparam CPB = 4;
  reg clk = 0; always #5 clk = ~clk;
  reg btn = 0, rx_line = 1;
  wire tx_line; wire [3:0] led;
  latency_test_top #(.CLKS_PER_BIT(CPB), .N(`NSIM)) dut (.CLK100MHZ(clk), .btn(btn), .uart_txd_in(rx_line),
                                                          .uart_rxd_out(tx_line), .led(led));
  task send(input [7:0] d);
    integer k;
    begin
      rx_line = 0; repeat (CPB) @(posedge clk);
      for (k = 0; k < 8; k = k + 1) begin rx_line = d[k]; repeat (CPB) @(posedge clk); end
      rx_line = 1; repeat (CPB * 2) @(posedge clk);
    end
  endtask
  reg [7:0] got [0:127];
  integer n = 0, j;
  reg [7:0] sh;
  always begin                                  // serial receiver
    @(negedge tx_line);
    repeat (CPB + CPB / 2) @(posedge clk);
    for (j = 0; j < 8; j = j + 1) begin sh[j] = tx_line; repeat (CPB) @(posedge clk); end
    got[n] = sh; n = n + 1;
  end
  integer t;
  initial begin
    repeat (100) @(posedge clk);
    send("P"); repeat (CPB * 40) @(posedge clk);
    $write("PING %0d %02x %02x\n", n, got[0], got[1]);
    n = 0;
    send("T"); send(8'h00);
    t = 0;
    while (n < 93 && t < 200000000) begin @(posedge clk); t = t + 1; end
    repeat (CPB * 20) @(posedge clk);
    $write("REPLY %0d", n);
    for (j = 0; j < n; j = j + 1) $write(" %02x", got[j]);
    $write("\n");
    $finish;
  end
endmodule
