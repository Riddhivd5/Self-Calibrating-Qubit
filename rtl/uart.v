// uart.v -- 8N1 UART receiver and transmitter. CLKS_PER_BIT = clock frequency / baud rate.
`timescale 1ns/1ps
module uart_rx #(parameter CLKS_PER_BIT = 100)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire       rx,
    output reg  [7:0] data,
    output reg        valid          // one-clock pulse per received byte with a correct stop bit
);
    (* ASYNC_REG = "TRUE" *) reg rx_m, rx_s;
    always @(posedge clk) begin rx_m <= rx; rx_s <= rx_m; end

    reg [1:0]  st;                   // 0 idle, 1 start, 2 data, 3 stop
    reg [15:0] cnt;
    reg [2:0]  n;
    always @(posedge clk) begin
        if (!rst_n) begin st <= 0; cnt <= 0; n <= 0; data <= 0; valid <= 1'b0; end
        else begin
            valid <= 1'b0;
            case (st)
                2'd0: if (!rx_s) begin st <= 2'd1; cnt <= 0; end
                2'd1: if (cnt == CLKS_PER_BIT/2 - 1) begin          // middle of the start bit
                          cnt <= 0; n <= 0; st <= rx_s ? 2'd0 : 2'd2;
                      end else cnt <= cnt + 1'b1;
                2'd2: if (cnt == CLKS_PER_BIT - 1) begin
                          cnt <= 0; data <= {rx_s, data[7:1]}; n <= n + 1'b1;
                          if (n == 3'd7) st <= 2'd3;
                      end else cnt <= cnt + 1'b1;
                default: if (cnt == CLKS_PER_BIT - 1) begin         // middle of the stop bit
                          valid <= rx_s; st <= 2'd0; cnt <= 0;
                      end else cnt <= cnt + 1'b1;
            endcase
        end
    end
endmodule

module uart_tx #(parameter CLKS_PER_BIT = 100)(
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] data,
    input  wire       start,         // pulse while ready is high
    output wire       ready,
    output reg        tx
);
    reg [9:0]  sh;
    reg [3:0]  n;
    reg [15:0] cnt;
    assign ready = (n == 0) && !start;
    always @(posedge clk) begin
        if (!rst_n) begin sh <= 10'h3ff; n <= 0; cnt <= 0; tx <= 1'b1; end
        else if (n == 0) begin
            tx <= 1'b1;
            if (start) begin sh <= {1'b1, data, 1'b0}; n <= 4'd10; cnt <= 0; end
        end else begin
            tx <= sh[0];
            if (cnt == CLKS_PER_BIT - 1) begin cnt <= 0; sh <= {1'b1, sh[9:1]}; n <= n - 1'b1; end
            else cnt <= cnt + 1'b1;
        end
    end
endmodule
