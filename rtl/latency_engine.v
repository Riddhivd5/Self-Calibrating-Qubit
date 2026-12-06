// ============================================================================
// latency_engine.v  --  on-chip test of the classifier latency while the boundary is re-centred.
//
// The classifier (discriminator.v) and the re-centring block (recentre.v) are wired as in board_top.v. On start the engine
// loads the re-centring block with fixed settings (latency_cfg.vh), then offers a new IQ point to both on every clock
// (or, with `gaps`, on about three clocks in four) until N points have been offered. The points come from a table
// (latency_points.mem: two Gaussian clouds) plus a slow ramp, so the boundary keeps moving.
//
// On every clock the engine checks, and counts what fails:
//   * each result appears exactly three clock edges after its input (a time stamp is stored with each input);
//     min and max input-to-result clocks are kept apart for points that entered while an update was running (busy)
//     and for the others (idle);
//   * a second classifier that keeps the first coefficients returns at the same time;
//   * each decision equals sign(a I + b Q + c) for the coefficients present when the point entered;
//   * the coefficients change only in the clock of the re-centring block's upd_done pulse.
// `control` puts one extra register behind the classifier outputs, so that the same test must report the result as late.
//
// Reference for the numbers: rtl/validate_latency_test.py (simulation) and results/board_latency/ (board).
// ============================================================================
`timescale 1ns/1ps
`ifndef DUT
`define DUT discriminator
`endif
module latency_engine #(
    parameter N           = 4194304,              // points offered per run
    parameter LUT_FILE    = "sigmoid_lut.mem",
    parameter POINTS_FILE = "latency_points.mem"  // 4096 words {I[15:0], Q[15:0]}
)(
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,                    // one-clock pulse
    input  wire         gaps,                     // sampled at start
    input  wire         control,                  // sampled at start
    output wire         running,
    output reg          done,                     // one-clock pulse; rec holds the result
    output wire [735:0] rec                       // 23 little-endian 32-bit fields, see below
);
`include "latency_cfg.vh"
    localparam OFFSH = (N > 4096) ? $clog2(N) - 12 : 0;

    // ---------------------------------------------------------------- the blocks under test
    reg                rc_load = 1'b0;
    reg                vin = 1'b0;
    reg signed [15:0]  ii = 0, qq = 0;
    wire               rdy, busy, upd, conf, ovf;
    wire signed [23:0] c0i, c0q, c1i, c1q;
    wire signed [15:0] a, b, c;
    wire        [15:0] ns;
    recentre #(.LUT_FILE(LUT_FILE)) u_rc (
        .clk(clk), .rst_n(rst_n), .load(rc_load),
        .init_c0i(C0I), .init_c0q(C0Q), .init_c1i(C1I), .init_c1q(C1Q), .inv_sig2(INV), .logit_prior(LP),
        .n_batch(NB), .eta(ETA), .in_valid(vin), .in_ready(rdy), .in_i(ii), .in_q(qq),
        .busy(busy), .upd_done(upd), .configured(conf), .overflow(ovf),
        .c0i(c0i), .c0q(c0q), .c1i(c1i), .c1q(c1q), .coef_a(a), .coef_b(b), .coef_c(c), .n_seen(ns));

    wire v0, s0;
    `DUT u_disc (.clk(clk), .rst_n(rst_n), .valid_in(vin), .i_in(ii), .q_in(qq), .coef_a(a), .coef_b(b), .coef_c(c),
                 .valid_out(v0), .state_bit(s0));
    reg v1 = 1'b0, s1 = 1'b0, ctl = 1'b0;                 // control: one more register
    always @(posedge clk) begin v1 <= v0; s1 <= s0; end
    wire vA = ctl ? v1 : v0;
    wire sA = ctl ? s1 : s0;

    reg signed [15:0] fa, fb, fc;                         // frozen copy of the first coefficients
    wire vB, sB;
    discriminator u_frozen (.clk(clk), .rst_n(rst_n), .valid_in(vin), .i_in(ii), .q_in(qq), .coef_a(fa), .coef_b(fb),
                            .coef_c(fc), .valid_out(vB), .state_bit(sB));

    // ---------------------------------------------------------------- stimulus
    (* rom_style = "block" *) reg [31:0] rom [0:4095];
    initial $readmemh(POINTS_FILE, rom);
    reg [31:0] rom_q = 0;
    reg [11:0] addr = 0;
    reg [22:0] kcnt = 0, k1 = 0;
    reg        issue1 = 1'b0, gp = 1'b0;
    reg [31:0] lfsr = 32'hACE1_2468;

    localparam S_IDLE = 3'd0, S_LOAD = 3'd1, S_CW = 3'd2, S_FZ = 3'd3, S_RUN = 3'd4, S_DRAIN = 3'd5, S_DONE = 3'd6;
    reg [2:0] st = S_IDLE;
    reg [5:0] wcnt = 0;
    reg       armed = 1'b0;
    assign running = (st != S_IDLE);

    wire issue = (st == S_RUN) && (kcnt != N) && (!gp || lfsr[1:0] != 2'b00);
    wire [15:0] off_i = {4'd0, k1 >> OFFSH};              // ramp 0 .. 4095 (about 0.125 of full scale) over the run
    wire [15:0] off_q = {5'd0, k1 >> OFFSH} >> 1;
    always @(posedge clk) begin
        lfsr   <= {lfsr[30:0], lfsr[31] ^ lfsr[21] ^ lfsr[1] ^ lfsr[0]};
        rom_q  <= rom[addr];
        issue1 <= issue;
        k1     <= kcnt;
        vin    <= issue1;
        ii     <= $signed(rom_q[31:16]) + $signed(off_i);
        qq     <= $signed(rom_q[15:0])  + $signed(off_q);
        if (issue) begin addr <= addr + 1'b1; kcnt <= kcnt + 1'b1; end
        if (st == S_IDLE && start) begin addr <= 0; kcnt <= 0; lfsr <= 32'hACE1_2468; end
    end

    // ---------------------------------------------------------------- checks
    // expected decision sign(a I + b Q + c) for the coefficients present at the input, in three register stages
    reg signed [31:0] pa = 0, pb = 0;
    reg signed [15:0] cc = 0;
    reg               eb = 1'b0, ep2 = 1'b0;
    wire signed [33:0] sum = $signed({{2{pa[31]}}, pa}) + $signed({{2{pb[31]}}, pb}) + ($signed(cc) <<< 15);
    reg [2:0]  vp = 0;                                    // input valid, three clock edges later
    reg [15:0] tsc = 0;                                   // free-running clock count
    reg [16:0] lbuf [0:15];                               // {busy at entry, clock count at entry} of points in flight
    reg [3:0]  wr = 0, rd = 0;
    reg [4:0]  inflight = 0;
    reg [47:0] prev = 0;
    reg [31:0] run = 0;
    wire clr = (st == S_IDLE) && start;

    reg [31:0] n_in, n_out, bad_t, bad_f, bad_s, n_upd, n_chg, bad_atom, during, rmin, rmax, taken, taken_busy, differ,
               novf, lmin_i, lmax_i, n_i, lmin_b, lmax_b, n_b, spurious, runclk;
    reg        gaps_q;
    wire [16:0] ent = lbuf[rd];
    wire [15:0] lat = tsc - ent[15:0];
    reg         lv = 1'b0, lb = 1'b0;                     // latency of one result, registered before the statistics
    reg  [15:0] lat_r = 0;
    wire        take_in  = armed && vin;
    wire        take_out = armed && vA;
    always @(posedge clk) begin
        tsc <= tsc + 1'b1;
        vp <= {vp[1:0], vin};
        pa <= ii * a; pb <= qq * b; cc <= c;
        eb <= (sum >= 0); ep2 <= eb;
        if (clr) begin
            n_in <= 0; n_out <= 0; bad_t <= 0; bad_f <= 0; bad_s <= 0; n_upd <= 0; n_chg <= 0; bad_atom <= 0; during <= 0;
            rmin <= 32'hFFFF_FFFF; rmax <= 0; taken <= 0; taken_busy <= 0; differ <= 0; novf <= 0;
            lmin_i <= 32'hFFFF_FFFF; lmax_i <= 0; n_i <= 0; lmin_b <= 32'hFFFF_FFFF; lmax_b <= 0; n_b <= 0;
            spurious <= 0; runclk <= 0; run <= 0; wr <= 0; rd <= 0; inflight <= 0; lv <= 1'b0;
            gaps_q <= gaps; gp <= gaps; ctl <= control;
        end else if (armed) begin
            runclk <= runclk + 1'b1;
            if (vin) begin
                n_in <= n_in + 1'b1; if (busy) during <= during + 1'b1;
                if (rdy) begin taken <= taken + 1'b1; if (busy) taken_busy <= taken_busy + 1'b1; end
                lbuf[wr] <= {busy, tsc}; wr <= wr + 1'b1;
            end
            lv <= 1'b0;
            if (vA) begin
                n_out <= n_out + 1'b1;
                if (sA != ep2) bad_s <= bad_s + 1'b1;
                if (sA != sB)    differ <= differ + 1'b1;
                if (inflight == 0) spurious <= spurious + 1'b1;
                else begin rd <= rd + 1'b1; lv <= 1'b1; lb <= ent[16]; lat_r <= lat; end
            end
            if (lv) begin
                if (lb) begin
                    n_b <= n_b + 1'b1;
                    if (lat_r < lmin_b) lmin_b <= lat_r;
                    if (lat_r > lmax_b) lmax_b <= lat_r;
                end else begin
                    n_i <= n_i + 1'b1;
                    if (lat_r < lmin_i) lmin_i <= lat_r;
                    if (lat_r > lmax_i) lmax_i <= lat_r;
                end
            end
            inflight <= inflight + (vin ? 1'b1 : 1'b0) - ((vA && inflight != 0) ? 1'b1 : 1'b0);
            if (vA != vp[2]) bad_t <= bad_t + 1'b1;       // result exactly three clock edges after the input
            if (vB != vA)    bad_f <= bad_f + 1'b1;
            if ({a, b, c} != prev) begin n_chg <= n_chg + 1'b1; if (!upd) bad_atom <= bad_atom + 1'b1; end
            if (upd) n_upd <= n_upd + 1'b1;
            if (ovf) novf <= novf + 1'b1;
            if (busy) run <= run + 1'b1;
            else if (run != 0) begin
                if (run < rmin) rmin <= run;
                if (run > rmax) rmax <= run;
                run <= 0;
            end
        end
        prev <= {a, b, c};
    end

    // ---------------------------------------------------------------- sequence
    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; wcnt <= 0; armed <= 1'b0; rc_load <= 1'b0; done <= 1'b0; fa <= 0; fb <= 0; fc <= 0;
        end else begin
            rc_load <= 1'b0; done <= 1'b0;
            case (st)
                S_IDLE:  if (start) begin rc_load <= 1'b1; wcnt <= 0; st <= S_LOAD; end
                S_LOAD:  if (wcnt != 6'd2) wcnt <= wcnt + 1'b1; else st <= S_CW;     // two clocks for the load to take effect
                S_CW:    if (conf && !busy) begin wcnt <= 0; st <= S_FZ; end
                S_FZ: begin
                    wcnt <= wcnt + 1'b1;
                    if (wcnt == 6'd3) begin fa <= a; fb <= b; fc <= c; armed <= 1'b1; st <= S_RUN; end
                end
                S_RUN:   if (kcnt == N) begin wcnt <= 0; st <= S_DRAIN; end
                S_DRAIN: begin
                    wcnt <= wcnt + 1'b1;
                    if (wcnt == 6'd31) begin armed <= 1'b0; st <= S_DONE; end
                end
                S_DONE:  begin done <= 1'b1; st <= S_IDLE; end
                default: st <= S_IDLE;
            endcase
        end
    end

    // result fields, little-endian, field 0 first:
    //  0 points_in           1 results_out        2 wrong result timing (clocks)   3 timing differs from frozen classifier
    //  4 wrong decisions     5 updates            6 coefficient changes            7 changes outside upd_done
    //  8 points in while an update ran   9 update length min   10 update length max   11 points taken by re-centring
    // 12 decisions differing from frozen 13 taken while busy or overflow  14 latency min idle  15 latency max idle
    // 16 points idle        17 latency min busy  18 latency max busy  19 points busy  20 results without input
    // 21 mode (bit 0 gaps, bit 1 control)  22 clocks of the run
    assign rec = {runclk, 30'd0, ctl, gaps_q, spurious, n_b, lmax_b, lmin_b, n_i, lmax_i, lmin_i, novf + taken_busy, differ,
                  taken, rmax, rmin, during, bad_atom, n_chg, n_upd, bad_s, bad_f, bad_t, n_out, n_in};
endmodule
