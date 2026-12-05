// attribution_tb.v -- file-driven testbench for attribution.v, used by rtl/validate_attribution_rtl.py.
// stimulus.txt, one operation per line:
//   c <addr> <data hex>      configuration write (0 bias, 1 af, 2 at)
//   s <shots>                set cfg_win_shots and pulse start (det_valid low)
//   b <word hex> <gap>       one beat, then <gap> idle clocks
//   w <clocks>               idle
// response.txt: one line per result "ref F T dF dT score readout" (T, dF, dT, score in two's-complement hex),
// then "overrun <0|1> clocks <n>".
`timescale 1ns/1ps
module attribution_tb;
    reg clk = 0, rst_n = 0;
    always #5 clk = ~clk;
    reg  [15:0] win = 16'd1;
    reg         we = 0, start = 0, dv = 0;
    reg  [1:0]  addr = 0;
    reg  [63:0] data = 0;
    reg  [23:0] bits = 0;
    wire        rv, rr, ro, rdone, busy, ov;
    wire [22:0] F;
    wire signed [39:0] T;
    wire signed [26:0] dF;
    wire signed [43:0] dT;
    wire signed [79:0] S;
    attribution dut (.clk(clk), .rst_n(rst_n), .cfg_win_shots(win), .cfg_we(we), .cfg_addr(addr), .cfg_data(data), .start(start),
                     .det_valid(dv), .det_bits(bits), .res_valid(rv), .res_ref(rr), .res_F(F), .res_T(T), .res_dF(dF), .res_dT(dT),
                     .res_score(S), .res_readout(ro), .ref_done(rdone), .busy(busy), .overrun(ov));
    integer fo, fi, r, n, gap, cycles = 0;
    reg [7:0] op;
    reg [63:0] v;
    always @(posedge clk) begin
        cycles <= cycles + 1;
        if (rv) begin
            $fwrite(fo, "%0d %0d %h %h %h %h %0d\n", rr, F, T, dF, dT, S, ro);
            if ((^{F, T, dF, dT, S, ro, rr}) === 1'bx) $display("X on output");
        end
    end
    initial begin
        fi = $fopen("stimulus.txt", "r");
        fo = $fopen("response.txt", "w");
        repeat (3) @(posedge clk);
        rst_n <= 1;
        @(posedge clk);
        while (!$feof(fi)) begin
            r = $fscanf(fi, " %c", op);
            if (r == 1) begin
                if (op == "c") begin
                    r = $fscanf(fi, "%d %h", n, v);
                    addr <= n; data <= v; we <= 1; @(posedge clk); we <= 0;
                end else if (op == "s") begin
                    r = $fscanf(fi, "%d", n);
                    win <= n; @(posedge clk); start <= 1; @(posedge clk); start <= 0; @(posedge clk);
                end else if (op == "b") begin
                    r = $fscanf(fi, "%h %d", v, gap);
                    bits <= v[23:0]; dv <= 1; @(posedge clk); dv <= 0;
                    repeat (gap) @(posedge clk);
                end else if (op == "w") begin
                    r = $fscanf(fi, "%d", n);
                    repeat (n) @(posedge clk);
                end
            end
        end
        repeat (8000) @(posedge clk);
        $fwrite(fo, "overrun %0d clocks %0d\n", ov, cycles);
        $fclose(fo);
        $finish;
    end
endmodule
