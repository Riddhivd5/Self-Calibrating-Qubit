// ============================================================================
// fire_rate_detector.v
//
// Syndrome drift monitor: the v5 fire-rate alarm (SPEC.md) in RTL. Bit-exact
// reference: rtl/detector_model.py.
//
// Input: detection-event bits, LANES per beat (e.g. one QEC round of 24
// ancillas per beat for d = 5). A window is cfg_win_beats valid beats.
//   1. start pulse      -> the next K = 6 windows are the healthy reference
//                          (assert start with det_valid low on that cycle
//                          and the two before it, so no beat is in flight)
//                          (record them right after calibration, as in v5)
//   2. after window 6   -> threshold T computed on chip by binary search
//                          (exact integer form of z > 3 and rise > 30%,
//                          including the 1e-4 floor on the standard deviation)
//   3. every window     -> win_valid pulse with win_count; once armed,
//                          alarm = (win_count >= T)
//
// No DSP multiplier is used. All wide products (squares and the 1e8 scaling)
// share ONE bit-serial shift-and-add multiplier, which only runs while the
// reference is recorded and the threshold is searched. The per-beat path is
// a popcount and an adder.
//
// Timing rules:
//   * cfg_win_beats > 128 (a reference window is squared before the next ends)
//   * cfg_win_beats * LANES + 1 must fit in CNT_W bits
//   * the search takes under 2000 clocks (CNT_W = 24); `searching` is high
//     meanwhile. Windows that end during the search are reported unarmed.
//     `busy` is also high while a reference window count is squared.
// ============================================================================

(* use_dsp = "no" *)
module fire_rate_detector #(
    parameter LANES  = 24,          // detection-event bits per beat
    parameter CNT_W  = 24,          // window count width; must hold cfg_win_beats * LANES + 1
    parameter BEAT_W = 20           // width of cfg_win_beats
)(
    input  wire                 clk,
    input  wire                 rst_n,          // active-low synchronous reset

    input  wire [BEAT_W-1:0]    cfg_win_beats,  // beats per window (> 128); change it only on the start cycle
    input  wire                 start,          // pulse: record a new reference

    input  wire                 det_valid,
    input  wire [LANES-1:0]     det_bits,

    output reg                  win_valid,      // one-cycle pulse per completed window
    output reg  [CNT_W-1:0]     win_count,      // detection events in that window
    output reg                  armed,          // threshold valid for this window
    output reg                  alarm,          // armed && win_count >= threshold
    output reg  [CNT_W:0]       threshold,      // T (nmax + 1 means "never")
    output reg                  ref_done,       // reference recorded and threshold computed
    output wire                 searching,      // threshold calculation in progress
    output wire                 busy            // any reference or threshold arithmetic in progress (searching, or
                                                // squaring a reference window count); low again before the next window ends
);

    localparam K   = 6;
    localparam PCW = $clog2(LANES + 1);
    // widths of the calibration arithmetic (all exact; see detector_model.py)
    localparam S1W = CNT_W + 3;                  // sum of 6 counts
    localparam S2W = 2 * CNT_W + 3;              // sum of 6 squared counts
    localparam SQW = 2 * S1W;                    // S1^2 and V = 6*S2 - S1^2
    localparam AW  = SQW + 32;                   // 9 * max(1e8 * V, S1^2), and 1e8 * e^2
    localparam EW  = CNT_W + 5;                  // e = 6*mid - S1, signed
    localparam RW  = CNT_W + 10;                 // 60*mid and 13*S1 for the rise test
    localparam MPW = 32;                         // serial multiplier operand (>= S1W, EW and 27 bits for 1e8)
    localparam [MPW-1:0] SCALE_1E8 = 100000000;

    // ------------------------------------------------------------------ popcount
    function [PCW-1:0] popcount;
        input [LANES-1:0] x;
        integer j;
        begin
            popcount = 0;
            for (j = 0; j < LANES; j = j + 1) popcount = popcount + x[j];
        end
    endfunction

    reg [LANES-1:0] bits_s1;
    reg             v_s1, v_s2;
    reg [PCW-1:0]   pc_s2;

    always @(posedge clk) begin
        if (!rst_n) begin
            bits_s1 <= 0; v_s1 <= 1'b0; pc_s2 <= 0; v_s2 <= 1'b0;
        end else begin
            bits_s1 <= det_bits; v_s1 <= det_valid;
            pc_s2   <= popcount(bits_s1); v_s2 <= v_s1;
        end
    end

    // x * LANES as shifts and adds (LANES is a constant), so no DSP is inferred
    function [CNT_W:0] times_lanes;
        input [BEAT_W-1:0] x;
        integer j;
        reg [CNT_W:0] w;
        begin
            w = x;
            times_lanes = 0;
            for (j = 0; j < 31; j = j + 1) if ((LANES >> j) & 1) times_lanes = times_lanes + (w << j);
        end
    endfunction

    // ------------------------------------------------------------------ window accumulator
    reg [CNT_W-1:0]  acc;
    reg [BEAT_W-1:0] beat;
    reg              win_done;                   // one-cycle pulse, count in win_n
    reg [CNT_W-1:0]  win_n;

    always @(posedge clk) begin
        if (!rst_n || start) begin
            acc <= 0; beat <= 0; win_done <= 1'b0; win_n <= 0;
        end else begin
            win_done <= 1'b0;
            if (v_s2) begin
                if (beat == cfg_win_beats - 1) begin
                    win_n    <= acc + pc_s2;
                    win_done <= 1'b1;
                    acc      <= 0;
                    beat     <= 0;
                end else begin
                    acc  <= acc + pc_s2;
                    beat <= beat + 1'b1;
                end
            end
        end
    end

    // ------------------------------------------------------------------ reference and threshold search
    localparam S_IDLE = 4'd0, S_REF = 4'd1, S_REFSQ = 4'd2, S_SQ = 4'd3, S_V = 4'd4, S_VGO = 4'd5, S_AV = 4'd6,
               S_MAX = 4'd7, S_A = 4'd8, S_LOOP = 4'd9, S_P1 = 4'd10, S_P2 = 4'd11, S_E2 = 4'd12, S_E2S = 4'd13,
               S_RUN = 4'd14;

    reg [3:0]           st;
    reg [2:0]           k;
    reg [S1W-1:0]       s1;
    reg [S2W-1:0]       s2;
    reg [SQW-1:0]       sq, v;
    reg [AW-1:0]        av, mx, a;
    reg signed [EW-1:0] e;
    reg                 rise_ok;
    reg [CNT_W:0]       lo, hi, mid;
    reg [CNT_W:0]       nmax1;                    // nmax + 1

    // one shared bit-serial multiplier: prod = mc * mp, one multiplier bit per clock, stops when no bits remain
    reg [AW-1:0]        mc, prod;
    reg [MPW-1:0]       mp;
    wire                mdone = (mp == 0);

    // constant factors written as shifts and adds (K = 6)
    wire [EW-1:0]       mid_x   = mid;
    wire [EW-1:0]       mid6    = (mid_x << 2) + (mid_x << 1);
    wire signed [EW-1:0] e_w    = $signed(mid6) - $signed({{(EW-S1W){1'b0}}, s1});
    wire [RW-1:0]       mid_r   = mid;
    wire [RW-1:0]       s1_r    = s1;
    wire [RW-1:0]       rise_l  = (mid_r << 6) - (mid_r << 2);                      // 60 * mid
    wire [RW-1:0]       rise_r  = (s1_r << 3) + (s1_r << 2) + s1_r;                 // 13 * S1
    wire [SQW-1:0]      s2_x    = s2;
    wire [SQW-1:0]      s2_6    = (s2_x << 2) + (s2_x << 1);

    assign searching = (st != S_IDLE) && (st != S_REF) && (st != S_REFSQ) && (st != S_RUN);
    assign busy      = (st != S_IDLE) && (st != S_REF) && (st != S_RUN);

    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; k <= 0; s1 <= 0; s2 <= 0; sq <= 0; v <= 0; av <= 0; mx <= 0; a <= 0; e <= 0;
            rise_ok <= 1'b0; lo <= 0; hi <= 0; mid <= 0; nmax1 <= 0; threshold <= 0; ref_done <= 1'b0;
            mc <= 0; mp <= 0; prod <= 0;
        end else if (start) begin
            st <= S_REF; k <= 0; s1 <= 0; s2 <= 0; ref_done <= 1'b0; mp <= 0;
            nmax1 <= times_lanes(cfg_win_beats) + 1'b1;
        end else begin
            if (!mdone) begin                                   // the multiplier steps whenever it has work
                if (mp[0]) prod <= prod + mc;
                mc <= mc << 1;
                mp <= mp >> 1;
            end
            case (st)
                S_REF: if (win_done) begin
                    s1 <= s1 + win_n;
                    mc <= win_n; mp <= win_n; prod <= 0;        // win_n^2
                    st <= S_REFSQ;
                end
                S_REFSQ: if (mdone) begin
                    s2 <= s2 + prod[S2W-1:0];
                    k  <= k + 1'b1;
                    if (k == K - 1) begin
                        mc <= s1; mp <= s1; prod <= 0;          // S1^2
                        st <= S_SQ;
                    end else
                        st <= S_REF;
                end
                S_SQ:  if (mdone) begin sq <= prod[SQW-1:0]; st <= S_V; end
                S_V:   begin v <= s2_6 - sq; st <= S_VGO; end                       // K^2 * variance, >= 0
                S_VGO: begin mc <= v; mp <= SCALE_1E8; prod <= 0; st <= S_AV; end    // 1e8 * V
                S_AV:  if (mdone) begin av <= prod; st <= S_MAX; end
                S_MAX: begin mx <= (av > sq) ? av : sq; st <= S_A; end
                S_A:   begin a <= (mx << 3) + mx; lo <= 0; hi <= nmax1; st <= S_LOOP; end   // 9 * max
                S_LOOP: begin
                    if (lo < hi) begin
                        mid <= ({1'b0, lo} + {1'b0, hi}) >> 1;
                        st  <= S_P1;
                    end else begin
                        threshold <= lo; ref_done <= 1'b1; st <= S_RUN;
                    end
                end
                S_P1: begin
                    e       <= e_w;
                    rise_ok <= rise_l > rise_r;
                    st      <= S_P2;
                end
                S_P2: begin
                    if ((e > 0) && rise_ok) begin
                        mc <= e[EW-2:0]; mp <= e[EW-2:0]; prod <= 0;                 // e^2 (e > 0 here)
                        st <= S_E2;
                    end else begin
                        lo <= mid + 1'b1; st <= S_LOOP;
                    end
                end
                S_E2:  if (mdone) begin mc <= prod; mp <= SCALE_1E8; prod <= 0; st <= S_E2S; end
                S_E2S: if (mdone) begin
                    if (prod > a) hi <= mid;
                    else          lo <= mid + 1'b1;
                    st <= S_LOOP;
                end
                default: ;                                                           // S_IDLE, S_RUN
            endcase
        end
    end

    // ------------------------------------------------------------------ per-window output
    always @(posedge clk) begin
        if (!rst_n) begin                       // not cleared by start: a window ending as start arrives is still reported
            win_valid <= 1'b0; win_count <= 0; armed <= 1'b0; alarm <= 1'b0;
        end else begin
            win_valid <= win_done;
            if (win_done) begin
                win_count <= win_n;
                armed     <= (st == S_RUN);
                alarm     <= (st == S_RUN) && ({1'b0, win_n} >= threshold);
            end
        end
    end

endmodule
