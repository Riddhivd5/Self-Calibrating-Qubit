// recentre_tb.v -- file-driven testbench for recentre.v, used by rtl/validate_recentre_rtl.py.
// stimulus, one command per line:
//   0 c0i c0q c1i c1q inv_sig2 prior n_batch    load, after any update in progress has finished
//   3 c0i c0q c1i c1q inv_sig2 prior n_batch    load immediately (aborts whatever is in progress)
//   1 i q eta gap                              one point, after `gap` idle clocks; eta is held on the port
//   2                                          synchronous reset for two clocks
// response, one line per upd_done pulse: "c0i c0q c1i c1q a b c overflow"
`timescale 1ns/1ps
module recentre_tb;
    reg clk = 0, rst_n = 0, load = 0, in_valid = 0;
    reg signed [23:0] c0i_in = 0, c0q_in = 0, c1i_in = 0, c1q_in = 0, prior = 0;
    reg [27:0] inv = 0;
    reg [15:0] nb = 0, eta = 0;
    reg signed [15:0] in_i = 0, in_q = 0;
    wire in_ready, busy, upd_done, configured, overflow;
    wire signed [23:0] c0i, c0q, c1i, c1q;
    wire signed [15:0] a, b, c;
    wire [15:0] n_seen;
    recentre dut (.clk(clk), .rst_n(rst_n), .load(load), .init_c0i(c0i_in), .init_c0q(c0q_in), .init_c1i(c1i_in),
        .init_c1q(c1q_in), .inv_sig2(inv), .logit_prior(prior), .n_batch(nb), .eta(eta), .in_valid(in_valid),
        .in_ready(in_ready), .in_i(in_i), .in_q(in_q), .busy(busy), .upd_done(upd_done), .configured(configured),
        .overflow(overflow), .c0i(c0i), .c0q(c0q), .c1i(c1i), .c1q(c1q), .coef_a(a), .coef_b(b), .coef_c(c), .n_seen(n_seen));
    integer fi, fo, r, op, v1, v2, v3, v4, v5, v6, v7, g, guard;
    integer clocks = 0, busy_run = 0, busy_max = 0;
    reg taken;
    always #5 clk = ~clk;
    always @(posedge clk) begin
        clocks = clocks + 1;
        busy_run = busy ? busy_run + 1 : 0;
        if (busy_run > busy_max) busy_max = busy_run;
    end
    always @(negedge clk) if (upd_done) begin
        $fwrite(fo, "%0d %0d %0d %0d %0d %0d %0d %0d\n", c0i, c0q, c1i, c1q, a, b, c, overflow);
        if (^{c0i, c0q, c1i, c1q, a, b, c, overflow} === 1'bx) $fwrite(fo, "X\n");
    end
    task wait_idle;
        begin
            guard = 0;
            while (busy || !in_ready) begin
                @(negedge clk); guard = guard + 1;
                if (guard > 5000) begin $fwrite(fo, "HANG\n"); $fclose(fo); $finish; end
            end
        end
    endtask
    initial begin
        fi = $fopen("stimulus.txt", "r");
        fo = $fopen("response.txt", "w");
        repeat (3) @(negedge clk);
        rst_n = 1;
        while (!$feof(fi)) begin
            r = $fscanf(fi, "%d", op);
            if (r == 1) begin
                if (op == 0 || op == 3) begin
                    if (op == 0) wait_idle;
                    r = $fscanf(fi, "%d %d %d %d %d %d %d\n", v1, v2, v3, v4, v5, v6, v7);
                    @(negedge clk);
                    c0i_in = v1; c0q_in = v2; c1i_in = v3; c1q_in = v4; inv = v5; prior = v6; nb = v7; load = 1;
                    @(negedge clk); load = 0;
                    wait_idle;
                end else if (op == 1) begin
                    r = $fscanf(fi, "%d %d %d %d\n", v1, v2, v3, g);
                    repeat (g) @(negedge clk);
                    in_i = v1; in_q = v2; eta = v3; in_valid = 1;
                    guard = 0; taken = 0;
                    while (!taken) begin                  // taken on the rising edge where in_ready is high
                        taken = in_ready;
                        @(negedge clk); guard = guard + 1;
                        if (guard > 5000) begin $fwrite(fo, "HANG\n"); $fclose(fo); $finish; end
                    end
                    in_valid = 0;
                    in_i = $random; in_q = $random;        // junk between points
                end else begin
                    wait_idle;
                    @(negedge clk); rst_n = 0; repeat (2) @(negedge clk); rst_n = 1;
                end
            end
        end
        repeat (20) @(negedge clk);
        wait_idle;
        repeat (3) @(negedge clk);
        $display("clocks %0d busy_max %0d", clocks, busy_max);
        $fclose(fo);
        $finish;
    end
endmodule
