# build.tcl -- Vivado non-project build of rtl/board_top.v for the Arty A7-100T (xc7a100tcsg324-1).
# Run from the repo root (Windows or Linux):
#     vivado -mode batch -source rtl/build.tcl                 100 MHz build -> build/board_100mhz/
#     vivado -mode batch -source rtl/build.tcl -tclargs slow   50 MHz build (MMCM) -> build/board_50mhz/, if 100 MHz timing fails
# Writes board_top.bit, summary.txt (timing and totals), utilization*.txt, timing_summary.txt, drc.txt.

set rtl  [file normalize [file dirname [info script]]]
set root [file dirname $rtl]
set slow [expr {[lsearch -exact $argv slow] >= 0}]
set out  [file join $root build [expr {$slow ? "board_50mhz" : "board_100mhz"}]]
file mkdir $out
cd $rtl                                ;# sigmoid_lut.mem is read from here by $readmemh

read_verilog {board_top.v uart.v recentre.v fire_rate_detector.v discriminator.v attribution.v}
read_mem sigmoid_lut.mem
read_xdc board_top.xdc

if {$slow} {
    synth_design -top board_top -part xc7a100tcsg324-1 -include_dirs $rtl -generic USE_MMCM=1 -generic CLKS_PER_BIT=50 -generic TIMEOUT=25000000
} else {
    synth_design -top board_top -part xc7a100tcsg324-1 -include_dirs $rtl
}

# the sigmoid table must have been loaded: a block RAM in the re-centring block with non-zero contents
set rams [get_cells -hierarchical -filter {REF_NAME =~ RAMB* && NAME =~ *u_rc*}]
if {[llength $rams] != 1} {
    puts "BUILD ERROR: expected 1 block RAM (sigmoid table) in u_rc, found [llength $rams]"
    exit 1
}
set init [get_property INIT_00 [lindex $rams 0]]
if {![regexp {[1-9a-fA-F]} [lindex [split $init h] end]]} {
    puts "BUILD ERROR: the sigmoid table is empty ($init); sigmoid_lut.mem was not read"
    exit 1
}
report_utilization -file [file join $out utilization_synth.txt]

opt_design
place_design
phys_opt_design
route_design

report_utilization -file [file join $out utilization.txt]
report_utilization -hierarchical -file [file join $out utilization_hierarchical.txt]
report_timing_summary -max_paths 10 -file [file join $out timing_summary.txt]
report_drc -file [file join $out drc.txt]

set wns [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
set whs [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
set met [expr {$wns >= 0 && $whs >= 0}]
set u [report_utilization -return_string]
proc used {u name} {
    if {[regexp "\\|\\s*$name\\s*\\|\\s*(\[0-9.\]+)" $u -> n]} { return $n }
    return "?"
}
set lines [list \
    "part xc7a100tcsg324-1, design clock [expr {$slow ? 50 : 100}] MHz, Vivado [version -short]" \
    "worst setup slack (WNS) $wns ns, worst hold slack (WHS) $whs ns, timing met: [expr {$met ? "yes" : "NO"}]" \
    "Slice LUTs [used $u {Slice LUTs\*?}] of 63400, Slice Registers [used $u {Slice Registers}] of 126800, DSPs [used $u DSPs] of 240, Block RAM tiles [used $u {Block RAM Tile}] of 135" \
    "per-block numbers: utilization_hierarchical.txt (u_det = drift monitor, u_rc = re-centring, u_attr = attribution, u_disc = classifier)"]
set fh [open [file join $out summary.txt] w]
foreach l $lines { puts $fh $l; puts "RESULT $l" }
close $fh

write_bitstream -force [file join $out board_top.bit]
if {$met} {
    puts "RESULT bitstream written: [file join $out board_top.bit]"
} else {
    puts "RESULT TIMING NOT MET: bitstream written but do not trust it; rebuild with -tclargs slow"
}
