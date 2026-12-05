// ============================================================================
// attribution.v  --  readout-vs-physical attribution of a drift from the
// syndrome stream (d = 5 rotated memory circuit: 120 detectors per shot,
// delivered as 5 beats of 24 detection events, the same beats the drift
// monitor receives), calibrated against reference windows.
// Reference: rtl/attribution_model.py (bit-exact).
//
// Per window of cfg_win_shots shots it computes
//   F = sum of per-detector counts                          (fire rate)
//   T = N*B - sum over the 96 pairs of c_a*c_b              (round-to-round correlation)
// The first 6 windows after start are the reference (sums Fs, Ts). Then
//   dF = 6F - Fs, dT = 6T - Ts
//   score = bias + af*dF + at*dT;  readout = (score >= 0)
// Reference windows are reported with res_ref = 1, score 0, readout 0.
//
// Per-detector counts live in distributed RAM, double-buffered: the window
// that has just ended is evaluated while the next one is counted.
// Rules:
//   * start (one clock, det_valid low) begins window 0 and a new reference
//   * cfg_win_shots in 1..65535; change it and the configuration only while idle
//   * the evaluation (about 2500 clocks) must end before the next window ends;
//     if not, `overrun` is set and that next result is not produced
//   * beats of a shot arrive in order: detector 24*p + j is bit j of beat p
// ============================================================================
`timescale 1ns/1ps

(* use_dsp = "no" *)
module attribution (
    input  wire               clk,
    input  wire               rst_n,
    input  wire [15:0]        cfg_win_shots,
    input  wire               cfg_we,
    input  wire [1:0]         cfg_addr,        // 0 bias (64 bits, signed), 1 af, 2 at (32 bits, signed)
    input  wire [63:0]        cfg_data,
    input  wire               start,
    input  wire               det_valid,
    input  wire [23:0]        det_bits,
    output reg                res_valid,       // one clock per evaluated window
    output reg                res_ref,         // this window was a reference window
    output reg  [22:0]        res_F,
    output reg  signed [39:0] res_T,
    output reg  signed [26:0] res_dF,
    output reg  signed [43:0] res_dT,
    output reg  signed [79:0] res_score,
    output reg                res_readout,
    output wire               ref_done,
    output wire               busy,
    output reg                overrun
);
    `include "attr_layout.vh"

    // ---------------------------------------------------------------- configuration
    reg signed [63:0] bias;
    reg signed [31:0] af, at;
    always @(posedge clk) begin
        if (!rst_n) begin
            bias <= 0; af <= 0; at <= 0;
        end else if (cfg_we) begin
            case (cfg_addr)
                2'd0: bias <= cfg_data;
                2'd1: af   <= cfg_data[31:0];
                2'd2: at   <= cfg_data[31:0];
                default: ;
            endcase
        end
    end

    // ---------------------------------------------------------------- counting
    reg         running, bank_w;
    reg  [2:0]  p;                                   // beat within the shot
    reg  [15:0] shot;                                // shot within the window
    reg  [95:0] shot_bits;
    wire        last_beat = (p == 3'd4);
    wire        first_shot = (shot == 16'd0);
    wire        win_end = det_valid && running && last_beat && (shot == cfg_win_shots - 1'b1);

    // per lane: 16 x 16-bit distributed RAM, address {bank, beat}
    reg  [3:0]  raddr;                               // evaluation read address {bank, beat}
    wire [15:0] rd [0:23];
    genvar g;
    generate
        for (g = 0; g < 24; g = g + 1) begin : lane
            reg  [15:0] mem [0:15];
            wire [3:0]  waddr = {bank_w, p};                                     // bank * 8 + beat
            wire [15:0] cur   = mem[waddr];
            always @(posedge clk)
                if (det_valid && running) mem[waddr] <= (first_shot ? 16'd0 : cur) + det_bits[g];
            assign rd[g] = mem[raddr];
        end
    endgenerate

    // pair co-firing of each complete shot, pipelined: AND vector, popcount, accumulate
    function [95:0] pair_and;
        input [119:0] d;
        integer k;
        reg [13:0] ab;
        begin
            for (k = 0; k < 96; k = k + 1) begin
                ab = pair_ab(k);
                pair_and[k] = d[ab[13:7]] & d[ab[6:0]];
            end
        end
    endfunction
    function [6:0] popcount96;
        input [95:0] v;
        integer k;
        begin
            popcount96 = 0;
            for (k = 0; k < 96; k = k + 1) popcount96 = popcount96 + v[k];
        end
    endfunction

    reg  [95:0] and_r;
    reg         and_v, and_first, and_last;
    reg  [6:0]  pc_r;
    reg         pc_v, pc_first, pc_last;
    reg  [22:0] b_acc, b_win;
    reg         b_ready;                             // b_win holds the finished window's B for one clock

    always @(posedge clk) begin
        if (!rst_n || start) begin
            running <= start; bank_w <= 1'b0; p <= 0; shot <= 0; shot_bits <= 0;
            and_v <= 1'b0; pc_v <= 1'b0; b_acc <= 0; b_win <= 0; b_ready <= 1'b0;
            and_r <= 0; and_first <= 1'b0; and_last <= 1'b0; pc_r <= 0; pc_first <= 1'b0; pc_last <= 1'b0;
        end else begin
            and_v <= 1'b0; pc_v <= 1'b0; b_ready <= 1'b0;
            if (det_valid && running) begin
                shot_bits[24 * p +: 24] <= det_bits;
                if (last_beat) begin
                    p <= 0;
                    and_r <= pair_and({det_bits, shot_bits});
                    and_v <= 1'b1; and_first <= first_shot; and_last <= win_end;
                    if (win_end) begin shot <= 0; bank_w <= ~bank_w; end
                    else shot <= shot + 1'b1;
                end else p <= p + 1'b1;
            end
            if (and_v) begin pc_r <= popcount96(and_r); pc_v <= 1'b1; pc_first <= and_first; pc_last <= and_last; end
            if (pc_v) begin
                if (pc_last) begin
                    b_win   <= (pc_first ? 23'd0 : b_acc) + pc_r;
                    b_ready <= 1'b1;
                    b_acc   <= 0;
                end else
                    b_acc <= (pc_first ? 23'd0 : b_acc) + pc_r;
            end
        end
    end

    // ---------------------------------------------------------------- serial multiplier (unsigned 80 x 40 -> 80)
    // (stepped inside the evaluation block below: one bit of mp per clock until mp is zero)
    reg  [79:0] mc;
    reg  [39:0] mp;
    reg  [79:0] prod;
    wire        mdone = (mp == 40'd0);

    // ---------------------------------------------------------------- evaluation
    localparam E_IDLE = 4'd0, E_PA = 4'd1, E_PB = 4'd2, E_PM = 4'd3, E_PW = 4'd4, E_FR = 4'd5, E_FA = 4'd6,
               E_NB = 4'd7, E_NBW = 4'd8, E_REF = 4'd9, E_S1 = 4'd10, E_S1W = 4'd11, E_S2 = 4'd12, E_S2W = 4'd13,
               E_OUT = 4'd14;
    reg  [3:0]  st;
    reg         bank_r;
    reg  [6:0]  k;                                   // pair or detector index
    reg  [15:0] ca;
    reg  [22:0] B, F;
    reg  [38:0] S;
    reg  [15:0] n_win;
    reg  signed [40:0] Tv;                           // T of this window
    reg  [2:0]  kref;                                // reference windows seen
    reg  [25:0] Fs;
    reg  signed [42:0] Ts;
    reg  signed [26:0] dF;
    reg  signed [43:0] dT;
    reg  signed [79:0] acc;
    reg         is_ref;

    assign busy     = (st != E_IDLE);
    assign ref_done = (kref == 3'd6);

    wire [13:0] ab_k = pair_ab(k);
    // count of detector i of the evaluated bank: lane i % 24, address {bank_r, i / 24}
    function [2:0] beat_of;  input [6:0] i; beat_of = (i >= 7'd96) ? 3'd4 : (i >= 7'd72) ? 3'd3 : (i >= 7'd48) ? 3'd2 : (i >= 7'd24) ? 3'd1 : 3'd0; endfunction
    function [4:0] lane_of;  input [6:0] i; lane_of = i - 7'd24 * beat_of(i); endfunction
    reg  [4:0]  rlane;
    wire [15:0] cval = rd[rlane];

    function [39:0] mag32; input signed [31:0] x; mag32 = x[31] ? {8'd0, -x} : {8'd0, x}; endfunction
    wire        dF_neg = dF[26];
    wire        dT_neg = dT[43];
    wire [26:0] dF_mag = dF_neg ? -dF : dF;
    wire [43:0] dT_mag = dT_neg ? -dT : dT;

    always @(posedge clk) begin
        if (!rst_n || start) begin
            st <= E_IDLE; res_valid <= 1'b0; overrun <= 1'b0; bank_r <= 0; k <= 0; raddr <= 0; rlane <= 0;
            mc <= 0; mp <= 0; prod <= 0; res_ref <= 1'b0; res_F <= 0; res_T <= 0; res_dF <= 0; res_dT <= 0; res_score <= 0;
            res_readout <= 1'b0; n_win <= cfg_win_shots; kref <= 0; Fs <= 0; Ts <= 0; dF <= 0; dT <= 0; is_ref <= 1'b0;
        end else begin
            res_valid <= 1'b0;
            if (!mdone) begin                            // serial multiplier step (loads below take precedence)
                if (mp[0]) prod <= prod + mc;
                mc <= mc << 1;
                mp <= mp >> 1;
            end
            if (b_ready && st != E_IDLE) overrun <= 1'b1;
            case (st)
                E_IDLE: if (b_ready) begin
                    bank_r <= ~bank_w;                    // bank_w already points at the next window
                    B <= b_win; n_win <= cfg_win_shots;
                    S <= 0; F <= 0; k <= 0; st <= E_PA;
                end
                // ---- sum over pairs of c_a * c_b
                E_PA: begin raddr <= {bank_r, beat_of(ab_k[13:7])}; rlane <= lane_of(ab_k[13:7]); st <= E_PB; end
                E_PB: begin ca <= cval; raddr <= {bank_r, beat_of(ab_k[6:0])}; rlane <= lane_of(ab_k[6:0]); st <= E_PM; end
                E_PM: begin mc <= {64'd0, ca}; mp <= {24'd0, cval}; prod <= 0; st <= E_PW; end
                E_PW: if (mdone) begin
                    S <= S + prod[38:0];
                    if (k == 7'd95) begin k <= 0; st <= E_FR; end
                    else begin k <= k + 1'b1; st <= E_PA; end
                end
                // ---- F = sum of the 120 counts
                E_FR: begin raddr <= {bank_r, beat_of(k)}; rlane <= lane_of(k); st <= E_FA; end
                E_FA: begin
                    F <= F + cval;
                    if (k == 7'd119) begin mc <= {57'd0, B}; mp <= {24'd0, n_win}; prod <= 0; st <= E_NB; end
                    else begin k <= k + 1'b1; st <= E_FR; end
                end
                E_NB: st <= E_NBW;                        // multiplier loaded last clock
                E_NBW: if (mdone) begin
                    Tv <= $signed({2'b00, prod[38:0]}) - $signed({2'b00, S});
                    st <= E_REF;
                end
                // ---- reference windows, or the rises over the reference
                E_REF: begin
                    if (!ref_done) begin
                        Fs <= Fs + F; Ts <= Ts + Tv; kref <= kref + 1'b1; is_ref <= 1'b1;
                        dF <= 0; dT <= 0; acc <= 0; st <= E_OUT;
                    end else begin
                        dF <= $signed({1'b0, ({3'd0, F} << 2) + ({3'd0, F} << 1)}) - $signed({1'b0, Fs});
                        dT <= (Tv <<< 2) + (Tv <<< 1) - Ts;
                        is_ref <= 1'b0; st <= E_S1;
                    end
                end
                // ---- score = bias + af*dF + at*dT (signed)
                E_S1: begin mc <= {53'd0, dF_mag}; mp <= mag32(af); prod <= 0; acc <= {{16{bias[63]}}, bias}; st <= E_S1W; end
                E_S1W: if (mdone) begin
                    acc <= (af[31] ^ dF_neg) ? acc - $signed(prod) : acc + $signed(prod);
                    mc <= {36'd0, dT_mag}; mp <= mag32(at); prod <= 0; st <= E_S2;
                end
                E_S2: st <= E_S2W;
                E_S2W: if (mdone) begin
                    acc <= (at[31] ^ dT_neg) ? acc - $signed(prod) : acc + $signed(prod);
                    st <= E_OUT;
                end
                E_OUT: begin
                    res_ref <= is_ref; res_F <= F; res_T <= Tv[39:0]; res_dF <= dF; res_dT <= dT; res_score <= acc;
                    res_readout <= !is_ref && !acc[79]; res_valid <= 1'b1; st <= E_IDLE;
                end
                default: st <= E_IDLE;
            endcase
        end
    end
endmodule
