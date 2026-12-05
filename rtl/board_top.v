// ============================================================================
// board_top.v  --  Arty A7-100T top level: classifier + drift monitor +
// boundary re-centring behind a UART (1 Mbaud, 8N1).
// Reference for every reply: rtl/board_model.py.
//
// The host does one request at a time and reads the whole reply before the
// next request (classify replies arrive while the points are being sent).
// All multi-byte fields are little-endian.
//
//   'P'                                   -> A5 01
//   'C' c0i[3] c0q[3] c1i[3] c1q[3] inv_sig2[4] prior[3] eta_quiet[2]
//       eta_alarm[2] flags[1] n_batch[2]  -> status   (flags bit 0: gated)
//   'S' win_beats[3]                      -> 00       (new detector reference)
//   'D' count[3] count * beat[3]          -> status   (syndrome beats)
//   'M' count[2] count * (I[2] Q[2])      -> ceil(count/8) bytes of decisions,
//                                            first point in bit 0
//   'U' count[2] count * (I[2] Q[2])      -> status updates_done_in_this_command
//   'A' addr[1] value[8]                  -> status   (attribution configuration: 0 bias, 1 af, 2 at,
//                                            3 window length in shots; see attribution.v)
//   'R'                                   -> 74-byte record (see board_model.py)
//   anything else, or an illegal argument -> EE
//
// status: 0 overflow, 1 configured, 2 reference done, 3 last window armed,
//         4 last window alarmed, 5 gated, 6 point overrun, 7 command timed out
// The host measures the clock rate from the timestamp in the record (100 MHz, or 50 MHz when built with USE_MMCM = 1).
// A command left incomplete for TIMEOUT clocks is dropped (re-send 'C' and 'S'
// afterwards). Push button 0 resets the design.
//
// Update step size: eta = eta_alarm if (gated, reference done and the last
// window alarmed) else eta_quiet. Frozen baseline: eta_quiet = 0, not gated.
// Fixed or always-fast: eta_quiet = that value, not gated. Periodic labelled
// recalibration: the host re-sends 'C' with new centroids.
// ============================================================================
`timescale 1ns/1ps
module board_top #(
    parameter CLKS_PER_BIT = 100,                 // 100 MHz / 1 Mbaud
    parameter TIMEOUT      = 50000000,            // 0.5 s
    parameter LUT_FILE     = "sigmoid_lut.mem",
    parameter USE_MMCM     = 0                    // 1: run the design at 50 MHz from an MMCM (then CLKS_PER_BIT = 50)
)(
    input  wire       CLK100MHZ,
    input  wire [0:0] btn,
    input  wire       uart_txd_in,                // host -> FPGA
    output wire       uart_rxd_out,               // FPGA -> host
    output wire [3:0] led
);
    wire clk, locked;
    generate
        if (USE_MMCM) begin : g_mmcm                    // 100 MHz in, VCO 1000 MHz, 50 MHz out
            wire fb, clk50;
            MMCME2_BASE #(.CLKIN1_PERIOD(10.0), .CLKFBOUT_MULT_F(10.0), .DIVCLK_DIVIDE(1), .CLKOUT0_DIVIDE_F(20.0))
                u_mmcm (.CLKIN1(CLK100MHZ), .CLKFBIN(fb), .CLKFBOUT(fb), .CLKOUT0(clk50), .LOCKED(locked), .PWRDWN(1'b0), .RST(1'b0),
                        .CLKOUT0B(), .CLKOUT1(), .CLKOUT1B(), .CLKOUT2(), .CLKOUT2B(), .CLKOUT3(), .CLKOUT3B(), .CLKOUT4(),
                        .CLKOUT5(), .CLKOUT6(), .CLKFBOUTB());
            BUFG u_bufg (.I(clk50), .O(clk));
        end else begin : g_direct
            assign clk = CLK100MHZ;
            assign locked = 1'b1;
        end
    endgenerate

    // ---------------------------------------------------------------- reset: power-on, clock lock and button
    reg [4:0] por = 0;
    (* ASYNC_REG = "TRUE" *) reg b0 = 1'b0, b1 = 1'b0, l0 = 1'b0, l1 = 1'b0;
    reg rst_n = 1'b0;
    always @(posedge clk) begin
        b0 <= btn[0]; b1 <= b0;
        l0 <= locked; l1 <= l0;
        if (!l1) por <= 0;
        else if (!por[4]) por <= por + 1'b1;
        rst_n <= por[4] && !b1;
    end

    // ---------------------------------------------------------------- UART
    wire [7:0] rx_data;
    wire       rx_valid;
    uart_rx #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_rx (.clk(clk), .rst_n(rst_n), .rx(uart_txd_in), .data(rx_data), .valid(rx_valid));
    reg  [7:0] tx_data;
    reg        tx_start;
    wire       tx_ready;
    uart_tx #(.CLKS_PER_BIT(CLKS_PER_BIT)) u_tx (.clk(clk), .rst_n(rst_n), .data(tx_data), .start(tx_start), .ready(tx_ready),
                                                  .tx(uart_rxd_out));

    // ---------------------------------------------------------------- re-centring
    reg                rc_load, rc_valid;
    reg  signed [23:0] cfg_c0i, cfg_c0q, cfg_c1i, cfg_c1q, cfg_prior;
    reg         [27:0] cfg_inv;
    reg         [15:0] cfg_eta_q, cfg_eta_a, cfg_nb;
    reg                gated;
    reg signed  [15:0] pt_i, pt_q;
    wire               rc_ready, rc_busy, rc_upd, rc_conf, rc_ovf;
    wire signed [23:0] c0i, c0q, c1i, c1q;
    wire signed [15:0] coef_a, coef_b, coef_c;
    wire        [15:0] n_seen;
    wire        [15:0] eta_sel;

    recentre #(.LUT_FILE(LUT_FILE)) u_rc (
        .clk(clk), .rst_n(rst_n), .load(rc_load),
        .init_c0i(cfg_c0i), .init_c0q(cfg_c0q), .init_c1i(cfg_c1i), .init_c1q(cfg_c1q),
        .inv_sig2(cfg_inv), .logit_prior(cfg_prior), .n_batch(cfg_nb), .eta(eta_sel),
        .in_valid(rc_valid), .in_ready(rc_ready), .in_i(pt_i), .in_q(pt_q),
        .busy(rc_busy), .upd_done(rc_upd), .configured(rc_conf), .overflow(rc_ovf),
        .c0i(c0i), .c0q(c0q), .c1i(c1i), .c1q(c1q), .coef_a(coef_a), .coef_b(coef_b), .coef_c(coef_c), .n_seen(n_seen));

    // ---------------------------------------------------------------- classifier
    reg  disc_valid;
    wire disc_out_valid, disc_bit;
    discriminator u_disc (.clk(clk), .rst_n(rst_n), .valid_in(disc_valid), .i_in(pt_i), .q_in(pt_q),
                          .coef_a(coef_a), .coef_b(coef_b), .coef_c(coef_c), .valid_out(disc_out_valid), .state_bit(disc_bit));

    // ---------------------------------------------------------------- drift monitor
    reg         det_start, det_valid;
    reg  [23:0] det_bits;
    reg  [19:0] win_beats;
    wire        win_valid, det_armed, det_alarm, ref_done, searching, det_busy;
    wire [23:0] win_count;
    wire [24:0] threshold;
    fire_rate_detector #(.LANES(24), .CNT_W(24), .BEAT_W(20)) u_det (
        .clk(clk), .rst_n(rst_n), .cfg_win_beats(win_beats), .start(det_start), .det_valid(det_valid), .det_bits(det_bits),
        .win_valid(win_valid), .win_count(win_count), .armed(det_armed), .alarm(det_alarm), .threshold(threshold),
        .ref_done(ref_done), .searching(searching), .busy(det_busy));

    // ---------------------------------------------------------------- attribution (readout vs physical)
    reg         attr_we;
    reg  [1:0]  attr_addr;
    reg  [63:0] attr_data;
    reg  [15:0] attr_n;
    wire        attr_rv, attr_ro, attr_rf, attr_rdone, attr_busy, attr_ovf;
    wire [22:0] attr_F;
    wire signed [39:0] attr_T;
    wire signed [26:0] attr_dF;
    wire signed [43:0] attr_dT;
    wire signed [79:0] attr_S;
    attribution u_attr (.clk(clk), .rst_n(rst_n), .cfg_win_shots(attr_n), .cfg_we(attr_we), .cfg_addr(attr_addr), .cfg_data(attr_data),
                        .start(det_start), .det_valid(det_valid), .det_bits(det_bits), .res_valid(attr_rv), .res_ref(attr_rf),
                        .res_F(attr_F), .res_T(attr_T), .res_dF(attr_dF), .res_dT(attr_dT), .res_score(attr_S),
                        .res_readout(attr_ro), .ref_done(attr_rdone), .busy(attr_busy), .overrun(attr_ovf));
    reg         a_have, a_ro, a_rf;
    reg  [15:0] a_cnt;
    reg  [22:0] a_F;
    reg  [39:0] a_T;
    reg  [31:0] a_dF;
    reg  [47:0] a_dT;
    reg  [79:0] a_S;
    always @(posedge clk) begin
        if (!rst_n || det_start) begin
            a_have <= 1'b0; a_ro <= 1'b0; a_rf <= 1'b0; a_cnt <= 0; a_F <= 0; a_T <= 0; a_dF <= 0; a_dT <= 0; a_S <= 0;
        end else if (attr_rv) begin
            a_have <= 1'b1; a_ro <= attr_ro; a_rf <= attr_rf; a_cnt <= a_cnt + 1'b1; a_F <= attr_F; a_T <= attr_T;
            a_dF <= {{5{attr_dF[26]}}, attr_dF}; a_dT <= {{4{attr_dT[43]}}, attr_dT}; a_S <= attr_S;
        end
    end

    reg        last_armed, last_alarm;
    reg [23:0] last_count;
    reg [15:0] win_index;
    always @(posedge clk) begin
        if (!rst_n || det_start) begin
            last_armed <= 1'b0; last_alarm <= 1'b0; last_count <= 0; win_index <= 0;
        end else if (win_valid) begin
            last_armed <= det_armed; last_alarm <= det_alarm; last_count <= win_count; win_index <= win_index + 1'b1;
        end
    end

    assign eta_sel = (gated && ref_done && last_alarm) ? cfg_eta_a : cfg_eta_q;

    // ---------------------------------------------------------------- counters reported to the host
    reg [47:0] timestamp;                          // clocks since reset
    reg [15:0] busy_cnt, upd_clocks, upd_count, eta_used;
    reg        loading;
    always @(posedge clk) begin
        if (!rst_n) begin
            timestamp <= 0; busy_cnt <= 0; upd_clocks <= 0; upd_count <= 0; eta_used <= 0; loading <= 1'b0;
        end else begin
            timestamp <= timestamp + 1'b1;
            busy_cnt  <= rc_busy ? busy_cnt + 1'b1 : 16'd0;
            if (rc_load) begin
                loading <= 1'b1; upd_count <= 0; eta_used <= 0; upd_clocks <= 0;
            end else begin
                if (rc_valid && rc_ready && rc_conf && !rc_ovf) eta_used <= eta_sel;
                if (rc_upd) begin
                    upd_clocks <= busy_cnt;
                    if (loading) loading <= 1'b0;
                    else         upd_count <= upd_count + 1'b1;
                end
            end
        end
    end

    // ---------------------------------------------------------------- command engine
    localparam S_IDLE = 4'd0, S_ARG = 4'd1, S_PTS = 4'd2, S_BEATS = 4'd3, S_CWAIT = 4'd4, S_DWAIT = 4'd5,
               S_UWAIT = 4'd6, S_MWAIT = 4'd7, S_SEND = 4'd8, S_CW0 = 4'd9;

    reg [3:0]   st;
    reg [7:0]   cmd;
    reg [207:0] argbuf;                            // arguments, first byte ends up in bits [7:0] after alignment
    reg [4:0]   argn, argc;
    reg [23:0]  count;                             // points or beats still expected
    reg [1:0]   bn;                                // byte within a point or beat
    reg [23:0]  assem;
    reg         pt_pending, overrun, timed_out;
    reg [7:0]   mbyte;
    reg [2:0]   mbit;
    reg [15:0]  m_outstanding;
    reg         m_byte_ready;
    reg [7:0]   m_byte;
    reg [7:0]   ucount;
    reg [4:0]   wcnt;
    reg [31:0]  idle_cnt;
    reg [599:0] reply;                             // up to 75 bytes, sent from bits [7:0]
    reg [6:0]   reply_n;

    wire [7:0] status = {timed_out, overrun, gated, last_alarm, last_armed, ref_done, rc_conf, rc_ovf};

    // number of argument bytes of each command
    function [4:0] nargs;
        input [7:0] c;
        case (c)
            "C": nargs = 5'd26;
            "S": nargs = 5'd3;
            "D": nargs = 5'd3;
            "M": nargs = 5'd2;
            "U": nargs = 5'd2;
            "A": nargs = 5'd9;
            default: nargs = 5'd0;
        endcase
    endfunction

    wire [207:0] arg_next = {rx_data, argbuf[207:8]};                 // after the last byte, arguments are left-aligned
    wire [207:0] arg3     = arg_next >> (208 - 24);
    wire [207:0] arg2     = arg_next >> (208 - 16);
    wire [207:0] arg9     = arg_next >> (208 - 72);
    wire [247:0] arec = {a_S, a_dT, a_dF, a_T, 1'b0, a_F, a_cnt, 3'd0, attr_rdone, a_rf, attr_ovf, a_have, a_ro};
    wire [583:0] rec = {arec, timestamp, n_seen, upd_clocks, eta_used, upd_count, win_index,
                        {7'd0, (ref_done ? threshold : 25'd0)}, last_count,
                        coef_c, coef_b, coef_a, c1q, c1i, c0q, c0i, status};

    wire in_payload = (st == S_ARG) || ((st == S_PTS || st == S_BEATS) && count != 0);

    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; cmd <= 0; argbuf <= 0; argn <= 0; argc <= 0; count <= 0; bn <= 0; assem <= 0; pt_pending <= 1'b0;
            overrun <= 1'b0; timed_out <= 1'b0; mbyte <= 0; mbit <= 0; m_outstanding <= 0; m_byte_ready <= 1'b0; m_byte <= 0;
            ucount <= 0; wcnt <= 0; idle_cnt <= 0; reply <= 0; reply_n <= 0; tx_data <= 0; tx_start <= 1'b0;
            rc_load <= 1'b0; rc_valid <= 1'b0; disc_valid <= 1'b0; det_start <= 1'b0; det_valid <= 1'b0; det_bits <= 0;
            win_beats <= 0; cfg_c0i <= 0; cfg_c0q <= 0; cfg_c1i <= 0; cfg_c1q <= 0; cfg_prior <= 0; cfg_inv <= 0;
            cfg_eta_q <= 0; cfg_eta_a <= 0; cfg_nb <= 16'd1; gated <= 1'b0; pt_i <= 0; pt_q <= 0;
            attr_we <= 1'b0; attr_addr <= 0; attr_data <= 0; attr_n <= 0;
        end else begin
            rc_load <= 1'b0; disc_valid <= 1'b0; det_start <= 1'b0; det_valid <= 1'b0; tx_start <= 1'b0; attr_we <= 1'b0;

            idle_cnt <= (rx_valid || !in_payload) ? 32'd0 : idle_cnt + 1'b1;

            // a point offered to the re-centring block stays offered until it is taken
            if (rc_valid && rc_ready) begin rc_valid <= 1'b0; pt_pending <= 1'b0; end
            if (rc_upd && !loading) ucount <= ucount + 1'b1;

            // classifier results, packed eight to a byte
            if (disc_out_valid) begin
                m_outstanding <= m_outstanding - 1'b1;
                if (mbit == 3'd7 || (count == 0 && m_outstanding == 16'd1)) begin
                    m_byte <= mbyte | ({7'd0, disc_bit} << mbit); m_byte_ready <= 1'b1; mbyte <= 0; mbit <= 0;
                end else begin
                    mbyte <= mbyte | ({7'd0, disc_bit} << mbit); mbit <= mbit + 1'b1;
                end
            end
            if (m_byte_ready && tx_ready) begin tx_data <= m_byte; tx_start <= 1'b1; m_byte_ready <= 1'b0; end

            case (st)
                S_IDLE: if (rx_valid) begin
                    cmd <= rx_data; argn <= 0; argc <= nargs(rx_data); argbuf <= 0;
                    if (nargs(rx_data) != 0) st <= S_ARG;
                    else if (rx_data == "P") begin reply <= 344'h01A5; reply_n <= 7'd2; st <= S_SEND; end
                    else if (rx_data == "R") begin reply <= {rec, 8'h52}; reply_n <= 7'd74; st <= S_SEND; end
                    else begin reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND; end
                end
                S_ARG: if (rx_valid) begin
                    argbuf <= arg_next; argn <= argn + 1'b1;
                    if (argn == argc - 1'b1) begin
                        bn <= 0; pt_pending <= 1'b0;
                        case (cmd)
                            "C": begin
                                if (arg_next[207:192] == 16'd0) begin reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND; end
                                else begin
                                    cfg_c0i <= arg_next[23:0];    cfg_c0q <= arg_next[47:24];
                                    cfg_c1i <= arg_next[71:48];   cfg_c1q <= arg_next[95:72];
                                    cfg_inv <= arg_next[123:96];  cfg_prior <= arg_next[151:128];
                                    cfg_eta_q <= arg_next[167:152]; cfg_eta_a <= arg_next[183:168];
                                    gated <= arg_next[184];       cfg_nb <= arg_next[207:192];
                                    rc_load <= 1'b1; overrun <= 1'b0; timed_out <= 1'b0; rc_valid <= 1'b0;
                                    st <= S_CW0; wcnt <= 0;
                                end
                            end
                            "S": begin
                                if (arg3[23:0] <= 24'd128 || arg3[23:0] > 24'd699050) begin
                                    reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND;
                                end else begin
                                    win_beats <= arg3[19:0]; det_start <= 1'b1; reply <= 344'h00; reply_n <= 7'd1; st <= S_SEND;
                                end
                            end
                            "A": begin
                                if (arg9[7:0] < 8'd3) begin
                                    attr_we <= 1'b1; attr_addr <= arg9[1:0]; attr_data <= arg9[71:8];
                                    reply <= {592'd0, status}; reply_n <= 7'd1; st <= S_SEND;
                                end else if (arg9[7:0] == 8'd3) begin
                                    attr_n <= arg9[23:8]; reply <= {592'd0, status}; reply_n <= 7'd1; st <= S_SEND;
                                end else begin reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND; end
                            end
                            "D": begin
                                count <= arg3[23:0];
                                if (arg3[23:0] == 0) begin reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND; end
                                else st <= S_BEATS;
                            end
                            default: begin                                              // "M", "U"
                                count <= {8'd0, arg2[15:0]}; mbit <= 0; mbyte <= 0; m_outstanding <= 0; ucount <= 0;
                                if (arg2[15:0] == 0) begin reply <= 344'hEE; reply_n <= 7'd1; st <= S_SEND; end
                                else st <= S_PTS;
                            end
                        endcase
                    end
                end
                S_PTS: begin
                    if (rx_valid && count != 0) begin
                        assem <= {rx_data, assem[23:8]}; bn <= bn + 1'b1;
                        if (bn == 2'd3) begin
                            pt_i <= assem[15:0]; pt_q <= {rx_data, assem[23:16]}; count <= count - 1'b1;
                            if (cmd == "M") begin
                                disc_valid <= 1'b1;
                                m_outstanding <= m_outstanding + 1'b1 - (disc_out_valid ? 1'b1 : 1'b0);
                            end else begin
                                if (pt_pending && !(rc_valid && rc_ready)) overrun <= 1'b1;
                                rc_valid <= 1'b1; pt_pending <= 1'b1;
                            end
                        end
                    end
                    if (count == 0) st <= (cmd == "M") ? S_MWAIT : S_UWAIT;
                end
                S_MWAIT: if (m_outstanding == 0 && !m_byte_ready && !disc_valid && tx_ready) st <= S_IDLE;
                S_UWAIT: if (!pt_pending && !rc_valid && rc_ready && !rc_upd) begin
                    reply <= {328'd0, ucount, status}; reply_n <= 7'd2; st <= S_SEND;
                end
                S_BEATS: begin
                    if (rx_valid && count != 0) begin
                        assem <= {rx_data, assem[23:8]};
                        if (bn == 2'd2) begin
                            bn <= 0; det_bits <= {rx_data, assem[23:8]}; det_valid <= 1'b1; count <= count - 1'b1;
                        end else bn <= bn + 1'b1;
                    end
                    if (count == 0) begin st <= S_DWAIT; wcnt <= 0; end
                end
                S_DWAIT: begin                       // let the monitor pipeline drain and its reference arithmetic finish
                    if (wcnt != 5'd16) wcnt <= wcnt + 1'b1;
                    else if (!det_busy && !attr_busy) begin reply <= {336'd0, status}; reply_n <= 7'd1; st <= S_SEND; end
                end
                S_CW0: begin                         // give the load two clocks to take effect
                    if (wcnt != 5'd2) wcnt <= wcnt + 1'b1; else st <= S_CWAIT;
                end
                S_CWAIT: if (rc_conf && !rc_busy && !loading) begin reply <= {336'd0, status}; reply_n <= 7'd1; st <= S_SEND; end
                S_SEND: begin
                    if (reply_n == 0) begin
                        if (tx_ready) st <= S_IDLE;
                    end else if (tx_ready) begin
                        tx_data <= reply[7:0]; tx_start <= 1'b1; reply <= reply >> 8; reply_n <= reply_n - 1'b1;
                    end
                end
                default: st <= S_IDLE;
            endcase

            if (in_payload && !rx_valid && idle_cnt >= TIMEOUT) begin
                st <= S_IDLE; timed_out <= 1'b1; rc_valid <= 1'b0; pt_pending <= 1'b0; mbit <= 0; mbyte <= 0; count <= 0;
            end
        end
    end

    // ---------------------------------------------------------------- LEDs
    assign led = {ref_done && last_alarm, ref_done, rc_conf, timestamp[25]};

endmodule
