// ============================================================================
// latency_test_top.v  --  Arty A7-100T top level for the classifier latency test (rtl/latency_engine.v) behind the same
// UART as rtl/board_top.v (1 Mbaud, 8N1). It does not contain the drift monitor or the attribution block; it is a separate
// bitstream and leaves rtl/board_top.v and its results untouched.
//
//   'P'          -> A5 01
//   'T' mode[1]  -> 'T' followed by 23 little-endian 32-bit fields (93 bytes), see rtl/latency_engine.v
//                   mode bit 0: random idle clocks instead of a point on every clock
//                   mode bit 1: control, one extra register behind the classifier outputs (the test must report it late)
//   anything else -> EE
// A run takes about 45 ms (4,194,304 points) to 60 ms. Push button 0 resets the design.
// ============================================================================
`timescale 1ns/1ps
module latency_test_top #(
    parameter CLKS_PER_BIT = 100,                 // 100 MHz / 1 Mbaud
    parameter N            = 4194304,
    parameter LUT_FILE     = "sigmoid_lut.mem",
    parameter POINTS_FILE  = "latency_points.mem"
)(
    input  wire       CLK100MHZ,
    input  wire [0:0] btn,
    input  wire       uart_txd_in,
    output wire       uart_rxd_out,
    output wire [3:0] led
);
    wire clk = CLK100MHZ;

    reg [4:0] por = 0;
    (* ASYNC_REG = "TRUE" *) reg b0 = 1'b0, b1 = 1'b0;
    reg rst_n = 1'b0;
    always @(posedge clk) begin
        b0 <= btn[0]; b1 <= b0;
        if (!por[4]) por <= por + 1'b1;
        rst_n <= por[4] && !b1;
    end

    wire [7:0] rx_data;
    wire       rx_valid;
    uart_rx #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_rx (.clk(clk), .rst_n(rst_n), .rx(uart_txd_in), .data(rx_data), .valid(rx_valid));
    reg  [7:0] tx_data;
    reg        tx_start;
    wire       tx_ready;
    uart_tx #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_tx (.clk(clk), .rst_n(rst_n), .data(tx_data), .start(tx_start), .ready(tx_ready),
                                                  .tx(uart_rxd_out));

    reg         eng_start, eng_gaps, eng_ctl;
    wire        eng_running, eng_done;
    wire [735:0] rec;
    latency_engine #(.N(N), .LUT_FILE(LUT_FILE), .POINTS_FILE(POINTS_FILE)) u_eng (
        .clk(clk), .rst_n(rst_n), .start(eng_start), .gaps(eng_gaps), .control(eng_ctl),
        .running(eng_running), .done(eng_done), .rec(rec));

    localparam S_IDLE = 2'd0, S_ARG = 2'd1, S_RUN = 2'd2, S_SEND = 2'd3;
    reg [1:0]   st;
    reg [7:0]   cmd;
    reg [743:0] reply;                            // 93 bytes, sent from bits [7:0]
    reg [6:0]   reply_n;
    reg         ran;
    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; cmd <= 0; reply <= 0; reply_n <= 0; tx_data <= 0; tx_start <= 1'b0;
            eng_start <= 1'b0; eng_gaps <= 1'b0; eng_ctl <= 1'b0; ran <= 1'b0;
        end else begin
            tx_start <= 1'b0; eng_start <= 1'b0;
            case (st)
                S_IDLE: if (rx_valid) begin
                    cmd <= rx_data;
                    if (rx_data == "T") st <= S_ARG;
                    else begin
                        reply <= (rx_data == "P") ? 744'h01A5 : 744'hEE;
                        reply_n <= (rx_data == "P") ? 7'd2 : 7'd1;
                        st <= S_SEND;
                    end
                end
                S_ARG: if (rx_valid) begin
                    eng_gaps <= rx_data[0]; eng_ctl <= rx_data[1]; eng_start <= 1'b1; st <= S_RUN;
                end
                S_RUN: if (eng_done) begin
                    reply <= {rec, "T"}; reply_n <= 7'd93; ran <= 1'b1; st <= S_SEND;
                end
                S_SEND: begin
                    if (reply_n == 0) begin
                        if (tx_ready) st <= S_IDLE;
                    end else if (tx_ready) begin
                        tx_data <= reply[7:0]; tx_start <= 1'b1; reply <= reply >> 8; reply_n <= reply_n - 1'b1;
                    end
                end
            endcase
        end
    end

    assign led = {1'b0, ran, eng_running, 1'b1};
endmodule
