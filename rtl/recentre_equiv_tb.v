// recentre_equiv_tb.v -- the re-centring block (B) against a reference version (A, module recentre_ref) clock for clock.
// random stimulus: loads (also mid-batch), rare resets, random gaps, random and full-scale inputs, eta changes.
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
  integer cyc=0, bad=0, upd=0, loads=0, ovf=0, pts=0, seed, mode;
  wire [200:0] va = {ra,ba,ua,ca,oa,a0i,a0q,a1i,a1q,aa,ab,ac,an};
  wire [200:0] vb = {rb,bb,ub,cb,ob,b0i,b0q,b1i,b1q,ba_,bb_,bc,bn};
  function signed [23:0] rc; input integer m; begin
    case (m) 0: rc = ($random(seed) % 3000000); 1: rc = $random(seed); default: rc = ($random(seed) % 300000) + 2000000; endcase end endfunction
  task newcfg; begin
    mode = ($random(seed) & 7);
    c0i = rc(mode==7); c0q = rc(mode==7); c1i = rc(mode==7 ? 1 : 2); c1q = rc(mode==7 ? 1 : 2);
    inv = (mode==6) ? $random(seed) : (($random(seed) & 32'h3ffff) + 1000);
    lp = $random(seed) % 400000;
    nb = (mode==5) ? (($random(seed) & 3) + 1) : (($random(seed) & 255) + 1);
  end endtask
  initial begin
    seed = 12345; eta = 16'd20000; newcfg; ii=0; qq=0;
    repeat (3) @(posedge clk);
    while (cyc < 3000000) begin
      @(negedge clk);
      rst_n <= (($random(seed) & 32'hfffff) != 0);              // rare reset
      load  <= (($random(seed) & 32'h3fff) == 0) || (cyc == 5);  // occasional load, also mid-batch
      if (load) begin newcfg; loads = loads + 1; end
      in_valid <= (($random(seed) & 3) != 0);
      ii <= ($random(seed) & 1) ? $random(seed) : ($random(seed) % 12000);
      qq <= ($random(seed) & 1) ? $random(seed) : ($random(seed) % 12000);
      if (($random(seed) & 255) == 0) eta <= $random(seed);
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
