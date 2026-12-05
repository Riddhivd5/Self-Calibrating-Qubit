// ============================================================================
// recentre.v
//
// Label-free boundary re-centring (one EM + pi step per batch, then
// c <- c + eta (c_EM - c)). Bit-exact reference: rtl/recentre_model.py;
// number formats are documented there.
//
//   load pulse   -> take the initial centroids, constants and batch length,
//                   compute the logit and discriminator coefficients
//   in_valid     -> one unlabelled Q1.15 point, accepted when in_ready is high
//                   (about 11 clocks per point)
//   after n_batch points -> four divisions, eta step, new coefficients;
//                   eta is sampled when the last point of the batch is taken
//   upd_done     -> one-clock pulse when the coefficients of a batch update
//                   (or of a load) are valid on the outputs
//
// Arithmetic units: ONE registered 25 x 16 signed multiplier (one DSP48E1)
// for the four per-point products; one bit-serial multiplier and one
// bit-serial divider for the once-per-batch work; the sigmoid table is a
// synchronous ROM (sigmoid_lut.mem).
//
// Area: only the state, the flags, the outputs and the serial-multiplier counter
// are reset; every other register is written before it is read after a load.
// The per-point sums are cleared when a batch starts (after the coefficients),
// three adders are shared between clocks of the per-point sequence, range checks
// use sign-bit tests instead of comparators, the divider uses one subtractor,
// one saturator serves the three coefficients, and sums are no wider than their range.
//
// Input ranges: centroids signed 24 bit (|c| < 1), 1 <= n_batch <= 65535.
// If |alpha| or |beta| does not fit 25 bits signed, `overflow` is set, points
// are accepted and ignored and no further update happens until the next load.
// The discriminator coefficients stay those of the current centroids.
// ============================================================================

module recentre #(
    parameter LUT_FILE = "sigmoid_lut.mem"
)(
    input  wire                clk,
    input  wire                rst_n,          // active-low synchronous reset

    input  wire                load,           // pulse; overrides anything in progress
    input  wire signed [23:0]  init_c0i, init_c0q, init_c1i, init_c1q,   // FRAC 23
    input  wire        [27:0]  inv_sig2,       // FRAC 16, unsigned (sampled on load)
    input  wire signed [23:0]  logit_prior,    // FRAC 16 (sampled on load)
    input  wire        [15:0]  n_batch,        // points per update (sampled on load)
    input  wire        [15:0]  eta,            // Q0.16

    input  wire                in_valid,
    output wire                in_ready,
    input  wire signed [15:0]  in_i, in_q,     // Q1.15

    output wire                busy,           // computing coefficients or an update
    output reg                 upd_done,
    output reg                 configured,     // a load has completed
    output reg                 overflow,
    output reg  signed [23:0]  c0i, c0q, c1i, c1q,
    output reg  signed [15:0]  coef_a, coef_b, coef_c,      // Q1.15, for discriminator.v
    output reg         [15:0]  n_seen          // points in the current batch
);

    localparam SMW = 57;                       // serial multiplier: signed multiplicand (widest product 28 x 28 bits)
    localparam UMW = 28;                       // unsigned multiplier
    localparam NUMW = 56;                      // divider numerator magnitude
    localparam DENW = 28;                      // divider denominator: weights <= n * 4096 < 2^28
    localparam [DENW-1:0] MIN_WEIGHT = 40960;  // 10 * 4096

    localparam S_IDLE  = 5'd0,  S_SQ    = 5'd1,  S_SQW  = 5'd2,  S_H    = 5'd3,  S_ALW  = 5'd4,  S_BEW  = 5'd5,
               S_GAW   = 5'd6,  S_ACC   = 5'd7,  S_P1   = 5'd8,  S_P2   = 5'd9,  S_P3   = 5'd10, S_P4   = 5'd11,
               S_P5    = 5'd12, S_P6    = 5'd13, S_P7   = 5'd14, S_P8   = 5'd15, S_P9   = 5'd16, S_P10  = 5'd17,
               S_DSEL  = 5'd18, S_DIV   = 5'd19, S_DIFF = 5'd20, S_STEP = 5'd21, S_NEXT = 5'd22, S_ERR  = 5'd23,
               S_DGO   = 5'd24;

    reg [4:0] st;

    // ---------------------------------------------------------------- constants held from load
    reg        [27:0] inv_r;
    reg signed [23:0] prior_r;
    reg        [15:0] nb_r, eta_r;

    // ---------------------------------------------------------------- bit-serial multiplier
    reg signed [SMW-1:0] mc, sprod;
    reg        [UMW-1:0] mp;
    wire                 mdone = (mp == 0);

    // ---------------------------------------------------------------- coefficient computation
    reg [1:0]          sqk;                    // which of the four squares
    reg signed [48:0]  sqacc;                  // |c0|^2 - |c1|^2, FRAC 46; |sqacc| <= 2^47 fits 49 signed bits
    wire signed [27:0] h      = sqacc >>> 24;  // h = (|c0|^2 - |c1|^2) / 2, FRAC 23
    // w = c1 - c0, I component in S_H, Q component in S_ALW (the only clocks that use them): one subtractor
    wire signed [23:0] w_a    = (st == S_ALW) ? c1q : c1i;
    wire signed [23:0] w_b    = (st == S_ALW) ? c0q : c0i;
    wire signed [24:0] w      = $signed({w_a[23], w_a}) - $signed({w_b[23], w_b});
    wire signed [SMW-1:0] mshift = sprod >>> 23;

    function signed [15:0] sat16;              // (x >>> 8) saturated to 16 bits
        input signed [27:0] x;
        begin                                  // x >>> 8 fits in 16 bits exactly when x[27:23] are all equal
            if (x[27:23] == {5{x[27]}}) sat16 = x[23:8];
            else                        sat16 = x[27] ? 16'sh8000 : 16'sh7fff;
        end
    endfunction

    // mshift fits in 25 signed bits exactly when its bits from 24 up are all equal (no comparators needed)
    wire fits25 = (mshift[SMW-1:24] == {(SMW-24){mshift[24]}});
    // one saturator: each coefficient is saturated in the clock its operand is loaded into the multiplier (c1i - c0i in
    // S_H, c1q - c0q and h when S_ALW and S_BEW finish) and held until all three go to the outputs together in S_GAW
    wire signed [27:0] sat_in  = ((st == S_H) || (st == S_ALW)) ? w : h;
    wire signed [15:0] sat_out = sat16(sat_in);
    reg  signed [15:0] ca, cb, cc;

    reg signed [24:0] alpha, beta;
    reg signed [40:0] gamma;
    reg               alpha_ok;

    // ---------------------------------------------------------------- per-point path
    reg signed [15:0] pi_r, pq_r;
    reg signed [24:0] ma;                      // shared multiplier input registers
    reg signed [15:0] mb;
    reg signed [40:0] m;
    reg signed [47:0] acc;
    reg        [9:0]  idx;
    (* rom_style = "block" *) reg [12:0] lut [0:1023];
    reg        [12:0] rom_q, r;

    initial $readmemh(LUT_FILE, lut);

    always @(posedge clk) m <= ma * mb;        // the only DSP multiplier
    always @(posedge clk) rom_q <= lut[idx];

    wire signed [47:0] gamma_sh = $signed(gamma) <<< 15;
    wire signed [47:0] acc_sh   = acc >>> 25;
    // table index = clamp((acc >>> 25) + 512, 0, 1023), done by inspecting the upper bits instead of adding and comparing
    wire               in_range = (acc_sh[47:9] == {39{acc_sh[47]}});
    wire        [9:0]  idx_c    = in_range ? {~acc_sh[9], acc_sh[8:0]} : (acc_sh[47] ? 10'd0 : 10'd1023);

    reg        [27:0] R1;                      // sum r
    // r <= 4095, |x| <= 2^15, n <= 65535: |sum r*x| and |sum (4096 - r)*x| < 2^43, so 44 signed bits hold them exactly
    reg signed [43:0] XI1, XQ1;                // sum r*I, r*Q
    reg signed [31:0] SI, SQ;                  // sum I, Q
    // shared adders: each serves two clocks of the per-point sequence
    wire signed [47:0] acc_sum = ((st == S_P3) ? gamma_sh : acc) + $signed(m);            // S_P3, S_P4
    wire signed [43:0] xr_sum  = ((st == S_P9) ? XI1 : XQ1) + $signed(m);                  // S_P9, S_P10
    wire signed [31:0] s_sum   = (st == S_P9) ? SI + pi_r : SQ + pq_r;                     // S_P9, S_P10

    // ---------------------------------------------------------------- batch update
    reg [1:0]  j;                              // 0: c0 I, 1: c0 Q, 2: c1 I, 3: c1 Q
    // one centroid selector: sqk while squaring (S_SQ), j in the batch update
    wire        [1:0]  csel_k = (st == S_SQ) ? sqk : j;
    wire signed [23:0] csel   = (csel_k == 2'd0) ? c0i : (csel_k == 2'd1) ? c0q : (csel_k == 2'd2) ? c1i : c1q;
    wire        [23:0] sq_mag = csel[23] ? (~csel + 24'd1) : csel;
    wire [DENW-1:0] n_one   = {nb_r, 12'd0};                             // n * 4096
    wire [DENW-1:0] R0      = n_one - R1;
    // sum (1 - r) * x of component 0 = 4096 * sum x - sum r * x; I or Q is picked first, so one subtractor serves both
    wire signed [31:0] s_x  = j[0] ? SQ : SI;
    wire signed [43:0] x1   = j[0] ? XQ1 : XI1;
    wire signed [43:0] x0   = $signed({s_x, 12'd0}) - x1;
    wire signed [43:0] xsel = j[1] ? x1 : x0;
    wire [DENW-1:0]    rsel = j[1] ? R1 : R0;

    reg signed [43:0] xsel_r;                  // selected sum and weight, registered to keep the adder chains short
    reg [DENW-1:0]    rsel_r;
    wire [43:0]       xmag = xsel_r[43] ? (~xsel_r + 44'd1) : xsel_r;

    reg [NUMW-1:0]  dnum;                      // restoring divider: numerator shifts out, quotient shifts in
    reg [DENW:0]    drem;
    reg [DENW-1:0]  dden;
    reg             dneg;
    reg [5:0]       dcnt;
    wire [DENW:0]   rem_sh = {drem[DENW-1:0], dnum[NUMW-1]};
    wire [DENW+1:0] rdiff  = {1'b0, rem_sh} - {2'b00, dden};            // one subtractor: its sign is the comparison
    wire            ge     = ~rdiff[DENW+1];

    reg signed [25:0] e_c;                     // EM centroid of the selected component
    wire signed [25:0] diff = e_c - $signed({{2{csel[23]}}, csel});
    wire signed [SMW-1:0] stepv = sprod >>> 16;
    wire signed [23:0] c_new = csel + stepv[23:0];

    assign in_ready = (st == S_ACC) || (st == S_IDLE) || (st == S_ERR);
    assign busy     = !((st == S_ACC) || (st == S_IDLE) || (st == S_ERR) || (st >= S_P1 && st <= S_P10));

    always @(posedge clk) begin
        if (!rst_n) begin
            st <= S_IDLE; upd_done <= 1'b0; configured <= 1'b0; overflow <= 1'b0;
            c0i <= 0; c0q <= 0; c1i <= 0; c1q <= 0; coef_a <= 0; coef_b <= 0; coef_c <= 0; n_seen <= 0;
            mp <= 0;
        end else if (load) begin
            c0i <= init_c0i; c0q <= init_c0q; c1i <= init_c1i; c1q <= init_c1q;
            inv_r <= inv_sig2; prior_r <= logit_prior; nb_r <= n_batch;
            n_seen <= 0;
            sqk <= 0; sqacc <= 0; mp <= 0; upd_done <= 1'b0; configured <= 1'b0; overflow <= 1'b0;
            st <= S_SQ;
        end else begin
            upd_done <= 1'b0;
            if (!mdone) begin
                if (mp[0]) sprod <= sprod + mc;
                mc <= mc <<< 1;
                mp <= mp >> 1;
            end
            case (st)
                // ------------------------------------------------ coefficients from the current centroids
                S_SQ: begin
                    mc <= $signed({33'd0, sq_mag}); mp <= {4'd0, sq_mag}; sprod <= 0; st <= S_SQW;
                end
                S_SQW: if (mdone) begin
                    sqacc <= sqk[1] ? sqacc - $signed(sprod[48:0]) : sqacc + $signed(sprod[48:0]);
                    sqk   <= sqk + 2'd1;
                    st    <= (sqk == 2'd3) ? S_H : S_SQ;
                end
                S_H: begin
                    mc <= w; mp <= inv_r; sprod <= 0; ca <= sat_out; st <= S_ALW;      // w = c1i - c0i
                end
                S_ALW: if (mdone) begin
                    alpha <= mshift[24:0]; alpha_ok <= fits25;
                    mc <= w; mp <= inv_r; sprod <= 0; cb <= sat_out; st <= S_BEW;      // w = c1q - c0q
                end
                S_BEW: if (mdone) begin
                    beta <= mshift[24:0]; alpha_ok <= alpha_ok && fits25;
                    mc <= h; mp <= inv_r; sprod <= 0; cc <= sat_out; st <= S_GAW;
                end
                S_GAW: if (mdone) begin
                    gamma  <= $signed(mshift[40:0]) + prior_r;          // both signed: the prior may be negative
                    coef_a <= ca; coef_b <= cb; coef_c <= cc;
                    upd_done <= 1'b1; configured <= 1'b1;
                    R1 <= 0; XI1 <= 0; XQ1 <= 0; SI <= 0; SQ <= 0;       // sums start empty for the next batch
                    if (alpha_ok) st <= S_ACC;
                    else begin overflow <= 1'b1; st <= S_ERR; end
                end
                // ------------------------------------------------ one point
                S_ACC: if (in_valid) begin pi_r <= in_i; pq_r <= in_q; eta_r <= eta; st <= S_P1; end   // eta of the last point counts
                S_P1:  begin ma <= alpha; mb <= pi_r; st <= S_P2; end
                S_P2:  begin ma <= beta;  mb <= pq_r; st <= S_P3; end           // m <= alpha * I
                S_P3:  begin acc <= acc_sum; st <= S_P4; end                     // m <= beta * Q
                S_P4:  begin acc <= acc_sum; st <= S_P5; end
                S_P5:  begin
                    idx <= idx_c;
                    st  <= S_P6;
                end
                S_P6:  st <= S_P7;                                              // ROM read
                S_P7:  begin r <= rom_q; ma <= $signed({12'd0, rom_q}); mb <= pi_r; st <= S_P8; end
                S_P8:  begin mb <= pq_r; st <= S_P9; end                         // m <= r * I
                S_P9:  begin XI1 <= xr_sum; SI <= s_sum; st <= S_P10; end         // m <= r * Q
                S_P10: begin
                    XQ1 <= xr_sum;
                    R1  <= R1 + r;
                    SQ  <= s_sum;
                    n_seen <= n_seen + 16'd1;
                    if (n_seen + 16'd1 == nb_r) begin j <= 0; st <= S_DSEL; end
                    else st <= S_ACC;
                end
                // ------------------------------------------------ batch update, one component at a time
                S_DSEL: begin xsel_r <= xsel; rsel_r <= rsel; st <= S_DGO; end
                S_DGO: begin
                    if (rsel_r > MIN_WEIGHT) begin
                        dnum <= {4'd0, xmag, 8'd0}; dden <= rsel_r; dneg <= xsel_r[43]; drem <= 0; dcnt <= NUMW - 1; st <= S_DIV;
                    end else begin
                        e_c <= $signed({{2{csel[23]}}, csel}); st <= S_DIFF;     // keep this centroid
                    end
                end
                S_DIV: begin
                    drem <= ge ? rdiff[DENW:0] : rem_sh;
                    dnum <= {dnum[NUMW-2:0], ge};
                    if (dcnt == 0) begin
                        e_c <= dneg ? -$signed({dnum[24:0], ge}) : $signed({dnum[24:0], ge});
                        st  <= S_DIFF;
                    end else
                        dcnt <= dcnt - 6'd1;
                end
                S_DIFF: begin mc <= diff; mp <= {12'd0, eta_r}; sprod <= 0; st <= S_STEP; end
                S_STEP: if (mdone) begin
                    case (j)
                        2'd0: c0i <= c_new;
                        2'd1: c0q <= c_new;
                        2'd2: c1i <= c_new;
                        default: c1q <= c_new;
                    endcase
                    st <= S_NEXT;
                end
                S_NEXT: begin
                    if (j == 2'd3) begin
                        n_seen <= 0;
                        sqk <= 0; sqacc <= 0; st <= S_SQ;
                    end else begin
                        j <= j + 2'd1; st <= S_DSEL;
                    end
                end
                default: ;                                                       // S_IDLE, S_ERR
            endcase
        end
    end

endmodule
