// ============================================================================
// attribution.v  --  readout-vs-physical attribution of a drift from the
// syndrome stream (d = 5 rotated memory circuit: 120 detectors per shot,
// delivered as 5 beats of 24 detection events, the same beats the drift
// monitor receives). Reference: rtl/attribution_model.py (bit-exact).
//
// Per window of cfg_win_shots shots it computes
//   F = sum of per-detector counts                          (fire rate)
//   T = N*B - sum over the 96 pairs of c_a*c_b              (round-to-round correlation)
//   R = isqrt(24*sum h_k^2 - (sum h_k)^2), h_k = A_k*M_k    (per-ancilla asymmetry)
//   score = bias + af*F + at*T + ar*R;  readout = (score >= 0)
//
// Per-detector counts live in distributed RAM, double-buffered: the window
// that has just ended is evaluated while the next one is counted.
// Rules:
//   * start (one clock, det_valid low) begins window 0; windows follow back to back
//   * cfg_win_shots in 1..65535; change it and the configuration only while idle
//   * the evaluation (about 4000 clocks) must end before the next window ends;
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
    input  wire [4:0]         cfg_addr,        // 0..23 M_k (12 bits), 24 bias (64), 25 af, 26 at, 27 ar (32, signed)
    input  wire [63:0]        cfg_data,
    input  wire               start,
    input  wire               det_valid,
    input  wire [23:0]        det_bits,
    output reg                res_valid,       // one clock per evaluated window
    output reg  [22:0]        res_F,
    output reg  signed [39:0] res_T,
    output reg  [36:0]        res_R,
    output reg  signed [79:0] res_score,
    output reg                res_readout,
    output wire               busy,
    output reg                overrun
);
    `include "attr_layout.vh"

    // ---------------------------------------------------------------- configuration
    reg [11:0]        Mk [0:23];
    reg signed [63:0] bias;
    reg signed [31:0] af, at, ar;
    integer q;
    always @(posedge clk) begin
        if (!rst_n) begin
            for (q = 0; q < 24; q = q + 1) Mk[q] <= 12'd0;
            bias <= 0; af <= 0; at <= 0; ar <= 0;
        end else if (cfg_we) begin
            if (cfg_addr < 5'd24) Mk[cfg_addr] <= cfg_data[11:0];
            else case (cfg_addr)
                5'd24: bias <= cfg_data;
                5'd25: af   <= cfg_data[31:0];
                5'd26: at   <= cfg_data[31:0];
                5'd27: ar   <= cfg_data[31:0];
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

    // ---------------------------------------------------------------- serial multiplier (unsigned 40 x 40 -> 80)
    // (stepped inside the evaluation block below: one bit of mp per clock until mp is zero)
    reg  [79:0] mc;
    reg  [39:0] mp;
    reg  [79:0] prod;
    wire        mdone = (mp == 40'd0);

    // ---------------------------------------------------------------- evaluation
    localparam E_IDLE = 5'd0, E_PA = 5'd1, E_PB = 5'd2, E_PM = 5'd3, E_PW = 5'd4, E_OR = 5'd5, E_OA = 5'd6,
               E_HM = 5'd7, E_HW = 5'd8, E_SQ = 5'd9, E_SQW = 5'd10, E_H1 = 5'd11, E_H1W = 5'd12, E_NB = 5'd13,
               E_NBW = 5'd14, E_V = 5'd15, E_RT = 5'd16, E_S1 = 5'd17, E_S1W = 5'd18, E_S2 = 5'd19, E_S2W = 5'd20,
               E_S3 = 5'd21, E_S3W = 5'd22, E_OUT = 5'd23;
    reg  [4:0]  st;
    reg         bank_r;
    reg  [6:0]  k;                                   // pair or entry index
    reg  [15:0] ca;
    reg  [22:0] B, F;
    reg  [38:0] S;
    reg  [18:0] A;
    reg  [4:0]  anc_cur;
    reg         grp_last;
    reg  [30:0] h;
    reg  [35:0] H1;
    reg  [66:0] H2;
    reg  [73:0] V;                                   // one spare top bit for the two-bits-per-step square root
    reg  [38:0] T_mag;                               // N*B, then |T|
    reg         T_neg;
    reg  [36:0] Rr;
    reg  [39:0] rem;
    reg  [5:0]  ri;
    reg  signed [79:0] acc;
    reg  [15:0] n_win;

    assign busy = (st != E_IDLE);

    wire [13:0] ab_k  = pair_ab(k);
    wire [12:0] ord_k = ord_entry(k);
    // count of detector i of the evaluated bank: lane i % 24, address {bank_r, i / 24}
    function [2:0] beat_of;  input [6:0] i; beat_of = (i >= 7'd96) ? 3'd4 : (i >= 7'd72) ? 3'd3 : (i >= 7'd48) ? 3'd2 : (i >= 7'd24) ? 3'd1 : 3'd0; endfunction
    function [4:0] lane_of;  input [6:0] i; lane_of = i - 7'd24 * beat_of(i); endfunction
    reg  [4:0]  rlane;
    wire [15:0] cval = rd[rlane];

    // signed product helper: magnitude of a 32-bit signed coefficient
    function [39:0] mag32; input signed [31:0] x; mag32 = x[31] ? {8'd0, -x} : {8'd0, x}; endfunction

    always @(posedge clk) begin
        if (!rst_n || start) begin
            st <= E_IDLE; res_valid <= 1'b0; overrun <= 1'b0; bank_r <= 0; k <= 0; raddr <= 0; rlane <= 0;
            mc <= 0; mp <= 0; prod <= 0; res_F <= 0; res_T <= 0; res_R <= 0; res_score <= 0; res_readout <= 1'b0;
            n_win <= cfg_win_shots;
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
                    S <= 0; F <= 0; H1 <= 0; H2 <= 0; A <= 0; k <= 0; st <= E_PA;
                end
                // ---- sum over pairs of c_a * c_b
                E_PA: begin raddr <= {bank_r, beat_of(ab_k[13:7])}; rlane <= lane_of(ab_k[13:7]); st <= E_PB; end
                E_PB: begin ca <= cval; raddr <= {bank_r, beat_of(ab_k[6:0])}; rlane <= lane_of(ab_k[6:0]); st <= E_PM; end
                E_PM: begin mc <= {64'd0, ca}; mp <= {24'd0, cval}; prod <= 0; st <= E_PW; end
                E_PW: if (mdone) begin
                    S <= S + prod[38:0];
                    if (k == 7'd95) begin k <= 0; st <= E_OR; end
                    else begin k <= k + 1'b1; st <= E_PA; end
                end
                // ---- per-ancilla sums A_k (detectors grouped by ancilla), F, h_k, sum h, sum h^2
                E_OR: begin raddr <= {bank_r, beat_of(ord_k[6:0])}; rlane <= lane_of(ord_k[6:0]);
                            anc_cur <= ord_k[11:7]; grp_last <= ord_k[12]; st <= E_OA; end
                E_OA: begin
                    F <= F + cval;
                    if (grp_last) begin
                        mc <= {61'd0, A + cval}; mp <= {28'd0, Mk[anc_cur]}; prod <= 0; A <= 0; st <= E_HM;
                    end else begin
                        A <= A + cval; k <= k + 1'b1; st <= E_OR;
                    end
                end
                E_HM: st <= E_HW;                         // multiplier loaded last clock
                E_HW: if (mdone) begin
                    h <= prod[30:0]; H1 <= H1 + prod[30:0];
                    mc <= {49'd0, prod[30:0]}; mp <= {9'd0, prod[30:0]}; prod <= 0; st <= E_SQ;
                end
                E_SQ: st <= E_SQW;
                E_SQW: if (mdone) begin
                    H2 <= H2 + prod[61:0];
                    if (k == 7'd119) st <= E_H1;
                    else begin k <= k + 1'b1; st <= E_OR; end
                end
                // ---- V = 24*H2 - H1^2 ; N*B
                E_H1: begin mc <= {44'd0, H1}; mp <= {4'd0, H1}; prod <= 0; st <= E_H1W; end
                E_H1W: if (mdone) begin
                    V <= ({7'd0, H2} << 4) + ({7'd0, H2} << 3) - {1'b0, prod[72:0]};
                    mc <= {57'd0, B}; mp <= {24'd0, n_win}; prod <= 0; st <= E_NB;
                end
                E_NB: st <= E_NBW;
                E_NBW: if (mdone) begin
                    if (prod[38:0] >= S) begin T_mag <= prod[38:0] - S; T_neg <= 1'b0; end
                    else begin T_mag <= S - prod[38:0]; T_neg <= 1'b1; end
                    Rr <= 0; rem <= 0; ri <= 6'd36; st <= E_RT;
                end
                // ---- R = floor(sqrt(V)), two bits of V per clock
                E_RT: begin : rt
                    reg [39:0] r2, trial;
                    r2    = {rem[37:0], V[2 * ri + 1 -: 2]};
                    trial = {1'b0, Rr, 2'b01};
                    if (r2 >= trial) begin rem <= r2 - trial; Rr <= {Rr[35:0], 1'b1}; end
                    else begin rem <= r2; Rr <= {Rr[35:0], 1'b0}; end
                    if (ri == 6'd0) st <= E_S1; else ri <= ri - 1'b1;
                end
                // ---- score = bias + af*F + at*T + ar*R (signed)
                E_S1: begin mc <= {40'd0, mag32(af)}; mp <= {17'd0, F}; prod <= 0; acc <= {{16{bias[63]}}, bias}; st <= E_S1W; end
                E_S1W: if (mdone) begin
                    acc <= af[31] ? acc - $signed(prod) : acc + $signed(prod);
                    mc <= {40'd0, mag32(at)}; mp <= {1'd0, T_mag}; prod <= 0; st <= E_S2;
                end
                E_S2: st <= E_S2W;
                E_S2W: if (mdone) begin
                    acc <= (at[31] ^ T_neg) ? acc - $signed(prod) : acc + $signed(prod);
                    mc <= {40'd0, mag32(ar)}; mp <= {3'd0, Rr}; prod <= 0; st <= E_S3;
                end
                E_S3: st <= E_S3W;
                E_S3W: if (mdone) begin
                    acc <= ar[31] ? acc - $signed(prod) : acc + $signed(prod);
                    st <= E_OUT;
                end
                E_OUT: begin
                    res_F <= F; res_T <= T_neg ? -$signed({1'b0, T_mag}) : $signed({1'b0, T_mag});
                    res_R <= Rr; res_score <= acc; res_readout <= ~acc[79]; res_valid <= 1'b1; st <= E_IDLE;
                end
                default: st <= E_IDLE;
            endcase
        end
    end
endmodule
