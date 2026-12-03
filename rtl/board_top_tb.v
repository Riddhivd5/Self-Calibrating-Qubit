// board_top_tb.v -- drives board_top through its serial pins, used by rtl/validate_board.py.
// stimulus: one command per line: "n_send n_reply idle_clocks b0 b1 ... " (bytes in hex). The testbench sends the bytes,
// waits for n_reply bytes, then idles. response: one line per command with the bytes received (hex), or TIMEOUT / EXTRA.
`timescale 1ns/1ps
module board_top_tb;
    parameter CLKS_PER_BIT = 20;
    parameter HOST_BIT_NS  = 200;                 // host bit time; 10 ns clock
    parameter TIMEOUT      = 4000;
    reg clk = 0, rx = 1;
    reg [0:0] btn = 0;
    wire tx;
    wire [3:0] led;
    board_top #(.CLKS_PER_BIT(CLKS_PER_BIT), .TIMEOUT(TIMEOUT)) dut (.CLK100MHZ(clk), .btn(btn), .uart_txd_in(rx),
        .uart_rxd_out(tx), .led(led));
    always #5 clk = ~clk;

    reg [7:0] got [0:65535];
    integer ngot = 0;
    reg [7:0] byte_r;
    integer k;
    initial begin : receiver
        forever begin
            @(negedge tx);
            #(HOST_BIT_NS/2);
            if (tx === 1'b0) begin
                for (k = 0; k < 8; k = k + 1) begin #(HOST_BIT_NS); byte_r[k] = tx; end
                #(HOST_BIT_NS);
                if (tx !== 1'b1 || ^byte_r === 1'bx) begin $display("framing error at %0t", $time); byte_r = 8'hxx; end
                got[ngot] = byte_r; ngot = ngot + 1;
            end
        end
    end

    task send; input [7:0] b; integer j;
        begin
            rx = 0; #(HOST_BIT_NS);
            for (j = 0; j < 8; j = j + 1) begin rx = b[j]; #(HOST_BIT_NS); end
            rx = 1; #(HOST_BIT_NS);
        end
    endtask

    integer fi, fo, r, ns, nr, idle, j, waited;
    reg [7:0] b;
    initial begin
        fi = $fopen("stimulus.txt", "r");
        fo = $fopen("response.txt", "w");
        repeat (100) @(posedge clk);
        while (!$feof(fi)) begin
            r = $fscanf(fi, "%d %d %d", ns, nr, idle);
            if (r == 3) begin
                ngot = 0;
                #3;
                for (j = 0; j < ns; j = j + 1) begin r = $fscanf(fi, " %h", b); send(b); end
                waited = 0;
                while (ngot < nr && waited < 20000) begin repeat (10) @(posedge clk); waited = waited + 1; end
                if (ngot < nr) $fwrite(fo, "TIMEOUT %0d", ngot);
                repeat (15 * CLKS_PER_BIT + idle) @(posedge clk);
                if (ngot > nr) $fwrite(fo, "EXTRA ");
                for (j = 0; j < ngot; j = j + 1) $fwrite(fo, "%02h ", got[j]);
                $fwrite(fo, ".\n");
            end
        end
        $fclose(fo);
        $finish;
    end
endmodule
