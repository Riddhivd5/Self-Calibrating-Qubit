// fire_rate_detector_tb.v -- file-driven testbench for fire_rate_detector.v, used by rtl/validate_detector.py.
// stimulus file: one line per clock, "rst_n start det_valid det_bits(hex) win_beats(hex)".
// response file: one line per win_valid pulse, "cycle win_count armed alarm threshold ref_done" (decimal).
`timescale 1ns/1ps
module fire_rate_detector_tb;
    parameter LANES = 24;
    parameter CNT_W = 24;
    reg clk = 0, rst_n = 0, start = 0, det_valid = 0;
    reg [LANES-1:0] det_bits = 0;
    reg [19:0] win_beats = 0;
    wire win_valid, armed, alarm, ref_done;
    wire [CNT_W-1:0] win_count;
    wire [CNT_W:0] threshold;
    fire_rate_detector #(.LANES(LANES), .CNT_W(CNT_W)) dut (
        .clk(clk), .rst_n(rst_n), .cfg_win_beats(win_beats), .start(start), .det_valid(det_valid), .det_bits(det_bits),
        .win_valid(win_valid), .win_count(win_count), .armed(armed), .alarm(alarm), .threshold(threshold), .ref_done(ref_done));
    integer fi, fo, r, cyc;
    reg [31:0] a_rst, a_start, a_valid;
    reg [LANES-1:0] a_bits;
    reg [19:0] a_wb;
    initial begin
        fi = $fopen("stimulus.txt", "r");
        fo = $fopen("response.txt", "w");
        cyc = 0;
        while (!$feof(fi)) begin
            r = $fscanf(fi, "%d %d %d %h %h\n", a_rst, a_start, a_valid, a_bits, a_wb);
            if (r == 5) begin
                rst_n = a_rst[0]; start = a_start[0]; det_valid = a_valid[0]; det_bits = a_bits; win_beats = a_wb;
                #5 clk = 1;
                #1 if (win_valid) $fwrite(fo, "%0d %0d %0d %0d %0d %0d\n", cyc, win_count, armed, alarm, threshold, ref_done);
                if (^{win_valid, armed, alarm, ref_done, win_count, threshold} === 1'bx) $fwrite(fo, "X %0d\n", cyc);
                #4 clk = 0;
                cyc = cyc + 1;
            end
        end
        $fclose(fo);
        $finish;
    end
endmodule
