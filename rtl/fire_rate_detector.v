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
// Windows that end while the search is running are reported with armed = 0.
// The search takes at most 4 + 4 * (log2(nmax + 1) + 1) clocks (about 100
// for nmax < 2^24), so it finishes before the next window when
// cfg_win_beats > 128.
//
// Pipeline on the data path: register beat -> popcount -> accumulate.
// The threshold arithmetic runs once per calibration, one wide multiply per
// clock (sequential, not on the per-beat path).
// ============================================================================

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
    output reg                  ref_done        // reference recorded and threshold computed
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
    localparam S_IDLE = 4'd0, S_REF = 4'd1, S_A0 = 4'd2, S_A1 = 4'd3, S_A2 = 4'd4, S_A3 = 4'd5,
               S_LOOP = 4'd6, S_P1 = 4'd7, S_P2 = 4'd8, S_P3 = 4'd9, S_RUN = 4'd10;

    reg [3:0]           st;
    reg [2:0]           k;
    reg [S1W-1:0]       s1;
    reg [S2W-1:0]       s2;
    reg [SQW-1:0]       sq, v;
    reg [AW-1:0]        av, a;
    reg signed [EW-1:0] e;
    reg [2*EW-1:0]      e2;
    reg                 rise_ok;
    reg [CNT_W:0]       lo, hi, mid;
    reg [CNT_W:0]       nmax1;                    // nmax + 1

    wire [2*CNT_W-1:0]  n_sq   = win_n * win_n;
    wire [S1W:0]        mid6   = mid * K;
    wire signed [EW-1:0] e_w   = $signed({{(EW-S1W-1){1'b0}}, mid6}) - $signed({{(EW-S1W){1'b0}}, s1});
    wire [RW-1:0]       rise_l = mid * (10 * K);
    wire [RW-1:0]       rise_r = s1 * 13;
    wire [AW-1:0]       e2s    = e2 * 100000000;

    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; k <= 0; s1 <= 0; s2 <= 0; sq <= 0; av <= 0; a <= 0; v <= 0; e <= 0; e2 <= 0;
            rise_ok <= 1'b0; lo <= 0; hi <= 0; mid <= 0; nmax1 <= 0; threshold <= 0; ref_done <= 1'b0;
        end else if (start) begin
            st <= S_REF; k <= 0; s1 <= 0; s2 <= 0; ref_done <= 1'b0;
            nmax1 <= cfg_win_beats * LANES + 1;
        end else begin
            case (st)
                S_REF: if (win_done) begin
                    s1 <= s1 + win_n;
                    s2 <= s2 + n_sq;
                    k  <= k + 1'b1;
                    if (k == K - 1) st <= S_A0;
                end
                S_A0: begin sq <= s1 * s1; st <= S_A1; end
                S_A1: begin v <= K * s2 - sq; st <= S_A2; end                       // K^2 * variance, >= 0
                S_A2: begin av <= v * 100000000; st <= S_A3; end                     // 1e8 * V
                S_A3: begin a <= 9 * ((av > sq) ? av : sq); lo <= 0; hi <= nmax1; st <= S_LOOP; end
                S_LOOP: begin
                    if (lo < hi) begin
                        mid <= (lo + hi) >> 1;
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
                S_P2: begin e2 <= e * e; st <= S_P3; end
                S_P3: begin
                    if ((e > 0) && (e2s > a) && rise_ok) hi <= mid;
                    else                                             lo <= mid + 1'b1;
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
