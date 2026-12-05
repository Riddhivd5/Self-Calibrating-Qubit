// classifier_latency_tb.v -- the classifier (discriminator.v) and the re-centring block (recentre.v), wired as in
// board_top.v, with a new IQ point offered to both while coefficient updates run. A second classifier holds the first
// coefficients (frozen) on the same inputs. Run by rtl/validate_classifier_latency.py, which writes cfg.vh and
// points.hex. +gaps leaves the input idle in about one clock in four. -DDUT=<module> replaces the classifier under test.
`timescale 1ns/1ps
`ifndef DUT
`define DUT discriminator
`endif
module tb;
`include "cfg.vh"
  reg clk = 0, rst_n = 0, load = 0, vin = 0; always #5 clk = ~clk;
  reg signed [15:0] ii = 0, qq = 0; reg [31:0] mem [0:N-1];
  wire rdy, busy, upd, conf, ovf, vA, sA, vB, sB;
  wire signed [23:0] c0i, c0q, c1i, c1q; wire signed [15:0] a, b, c; wire [15:0] ns;
  reg signed [15:0] fa, fb, fc;                 // frozen copy of the first coefficients
  recentre #(.LUT_FILE("sigmoid_lut.mem")) u_rc (.clk(clk), .rst_n(rst_n), .load(load),
    .init_c0i(C0I), .init_c0q(C0Q), .init_c1i(C1I), .init_c1q(C1Q), .inv_sig2(INV), .logit_prior(LP), .n_batch(NB), .eta(ETA),
    .in_valid(vin), .in_ready(rdy), .in_i(ii), .in_q(qq), .busy(busy), .upd_done(upd), .configured(conf), .overflow(ovf),
    .c0i(c0i), .c0q(c0q), .c1i(c1i), .c1q(c1q), .coef_a(a), .coef_b(b), .coef_c(c), .n_seen(ns));
  `DUT live (.clk(clk), .rst_n(rst_n), .valid_in(vin), .i_in(ii), .q_in(qq), .coef_a(a), .coef_b(b), .coef_c(c),
             .valid_out(vA), .state_bit(sA));
  discriminator frozen (.clk(clk), .rst_n(rst_n), .valid_in(vin), .i_in(ii), .q_in(qq), .coef_a(fa), .coef_b(fb), .coef_c(fc),
                        .valid_out(vB), .state_bit(sB));
  reg [2:0] vp = 0, ep = 0;                     // input valid and expected decision, delayed by three clock edges
  integer seed = 5, gaps = 0;
  integer k = 0, nin = 0, nout = 0, bad_t = 0, bad_f = 0, bad_s = 0, bad_atom = 0, nupd = 0, nchg = 0, during = 0,
          taken = 0, taken_busy = 0, differ = 0, run = 0, minrun = 1000000000, maxrun = 0, novf = 0;
  reg signed [47:0] sum; reg [47:0] prev; reg armed = 0;
  always @(negedge clk) if (armed) begin
    ii <= mem[k][31:16]; qq <= mem[k][15:0];
    vin <= (k < N-1) && (gaps == 0 || ($random(seed) & 3) != 0);
    if (k < N-1) k <= k + 1;
  end
  always @(posedge clk) if (armed) begin
    sum = $signed(ii) * $signed(a) + $signed(qq) * $signed(b) + ($signed(c) <<< 15);   // coefficients present at the input
    vp <= {vp[1:0], vin}; ep <= {ep[1:0], (sum >= 0)};
    if (vin) begin
      nin = nin + 1; if (busy) during = during + 1;
      if (rdy) begin taken = taken + 1; if (busy) taken_busy = taken_busy + 1; end
    end
  end
  always @(negedge clk) if (armed) begin
    if (vA !== vp[2]) bad_t = bad_t + 1;                    // result exactly three clock edges after the input
    if (vB !== vA) bad_f = bad_f + 1;
    if (vA) begin nout = nout + 1; if (sA !== ep[2]) bad_s = bad_s + 1; if (sA !== sB) differ = differ + 1; end
    if ({a, b, c} !== prev) begin nchg = nchg + 1; if (!upd) bad_atom = bad_atom + 1; end
    prev = {a, b, c};
    if (upd) nupd = nupd + 1;
    if (ovf) novf = novf + 1;
    if (busy) run = run + 1;
    else if (run > 0) begin if (run < minrun) minrun = run; if (run > maxrun) maxrun = run; run = 0; end
  end
  initial begin
    if ($test$plusargs("gaps")) gaps = 1;
    $readmemh("points.hex", mem);
    repeat (5) @(posedge clk); @(negedge clk) rst_n = 1; @(negedge clk) load = 1; @(negedge clk) load = 0;
    wait (conf && !busy); repeat (3) @(negedge clk); fa = a; fb = b; fc = c; prev = {a, b, c}; armed = 1;
    wait (k == N-1); repeat (10) @(posedge clk);
    $display("RESULT %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d", nin, nout, bad_t, bad_f, bad_s,
             nupd, nchg, bad_atom, during, minrun, maxrun, taken, differ, novf + taken_busy);
    $finish;
  end
endmodule
