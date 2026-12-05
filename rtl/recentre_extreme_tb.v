// recentre_extreme_tb.v -- the re-centring block (B) against a reference version (A, module recentre_ref) clock for clock.
// worst-case stimulus: full-scale centroid corners, saturating gain, 65535-point batches of identical full-scale points, both priors.
// Every output is compared on every clock while not in reset (!== also catches X). Run by rtl/validate_recentre_equivalence.py.
// +stop ends the run at the first mismatching clock.
`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0, load=0, in_valid=0;
  reg signed [23:0] c0i,c0q,c1i,c1q; reg [27:0] inv; reg signed [23:0] lp; reg [15:0] nb, eta;
  reg signed [15:0] ii, qq;
  wire ra, rb, ba, bb, ua, ub, ca, cb, oa, ob;
  wire signed [23:0] a0i,a0q,a1i,a1q,b0i,b0q,b1i,b1q; wire signed [15:0] aa,ab,ac,ba_,bb_,bc; wire [15:0] an, bn;
  recentre_ref A(.clk(clk),.rst_n(rst_n),.load(load),.init_c0i(c0i),.init_c0q(c0q),.init_c1i(c1i),.init_c1q(c1q),.inv_sig2(inv),.logit_prior(lp),
    .n_batch(nb),.eta(eta),.in_valid(in_valid),.in_ready(ra),.in_i(ii),.in_q(qq),.busy(ba),.upd_done(ua),.configured(ca),.overflow(oa),
    .c0i(a0i),.c0q(a0q),.c1i(a1i),.c1q(a1q),.coef_a(aa),.coef_b(ab),.coef_c(ac),.n_seen(an));
  recentre B(.clk(clk),.rst_n(rst_n),.load(load),.init_c0i(c0i),.init_c0q(c0q),.init_c1i(c1i),.init_c1q(c1q),.inv_sig2(inv),.logit_prior(lp),
    .n_batch(nb),.eta(eta),.in_valid(in_valid),.in_ready(rb),.in_i(ii),.in_q(qq),.busy(bb),.upd_done(ub),.configured(cb),.overflow(ob),
    .c0i(b0i),.c0q(b0q),.c1i(b1i),.c1q(b1q),.coef_a(ba_),.coef_b(bb_),.coef_c(bc),.n_seen(bn));
  always #5 clk=~clk;
  integer cyc=0, bad=0, upd=0, loads=0, ovf=0, pts=0, seed, mode, cfg, nupd;
  wire [200:0] va = {ra,ba,ua,ca,oa,a0i,a0q,a1i,a1q,aa,ab,ac,an};
  wire [200:0] vb = {rb,bb,ub,cb,ob,b0i,b0q,b1i,b1q,ba_,bb_,bc,bn};
  initial begin
    eta = 16'd1; inv = 28'd4194304; lp = 0; nb = 16'd65535; ii = 0; qq = 0; in_valid = 0;
    repeat (3) @(posedge clk); rst_n <= 1;
    for (cfg = 0; cfg < 20; cfg = cfg + 1) begin
      // centroid layout: c0 at (-max,-max), c1 at (+max,+max), or mirrored; inputs: the four full-scale sign combinations
      if (cfg >= 16) begin                               // one centroid at the corner, the other at zero: |c0|^2 - |c1|^2 = +-2^47
        if (cfg[0]) begin c0i = 0; c0q = 0; c1i = -24'sd8388608; c1q = -24'sd8388608; end
        else        begin c0i = -24'sd8388608; c0q = -24'sd8388608; c1i = 0; c1q = 0; end
      end
      else if (cfg[2]) begin c0i = 24'sd8388607; c0q = 24'sd8388607; c1i = -24'sd8388608; c1q = -24'sd8388608; end
      else        begin c0i = -24'sd8388608; c0q = -24'sd8388608; c1i = 24'sd8388607; c1q = 24'sd8388607; end
      lp  = cfg[3] ? 24'sd8388607 : -24'sd8388608;
      ii  = cfg[0] ? -16'sd32768 : 16'sd32767;
      qq  = cfg[1] ? -16'sd32768 : 16'sd32767;
      @(negedge clk); load <= 1; @(negedge clk); load <= 0; loads = loads + 1;
      in_valid <= 1;
      nupd = upd;
      while (upd < nupd + 3) @(negedge clk);            // load result + two full 65535-point batches
      in_valid <= 0;
    end
    $display("cycles %0d mismatching cycles %0d updates %0d points %0d overflow-cycles %0d", cyc, bad, upd, pts, ovf);
    $finish;
  end
  always @(posedge clk) begin
    cyc = cyc + 1;
    if (rst_n) begin
      if (va !== vb) begin bad = bad + 1; if (bad < 5) $display("MISMATCH at cycle %0d: %h vs %h", cyc, va, vb); if ($test$plusargs("stop")) begin $display("cycles %0d mismatching cycles %0d updates %0d points %0d overflow-cycles %0d", cyc, bad, upd, pts, ovf); $finish; end end
      if (ua) upd = upd + 1; if (oa) ovf = ovf + 1; if (in_valid && ra) pts = pts + 1;
    end
  end
endmodule
