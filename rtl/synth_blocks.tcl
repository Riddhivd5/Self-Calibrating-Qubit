# synth_blocks.tcl -- each block on its own, out of context, placed and routed at a 100 MHz clock (default part xc7a100t):
# resources and register-to-register timing per block for the resource and latency table.
#     vivado -mode batch -source rtl/synth_blocks.tcl          (run from the repo root; about 10-15 minutes)
#     vivado -mode batch -source rtl/synth_blocks.tcl -tclargs xczu28dr-ffvg1517-2-e     (another part, e.g. an RFSoC)
# Writes build/blocks/<block>_utilization.txt, <block>_timing.txt and build/blocks/blocks_summary.txt
# (for another part: build/blocks_<part>/).
# Timing is register to register inside the block (its ports are not timed out of context).

set rtl  [file normalize [file dirname [info script]]]
set root [file dirname $rtl]
set part [expr {[llength $argv] ? [lindex $argv 0] : "xc7a100tcsg324-1"}]
if {[llength [get_parts -quiet $part]] == 0} {
    puts "SYNTH ERROR: part $part is not installed in this Vivado (add its device family with the installer, and check the licence covers it)"
    exit 1
}
set out  [file join $root build [expr {$part eq "xc7a100tcsg324-1" ? "blocks" : "blocks_$part"}]]
file mkdir $out
cd $rtl

# block, source, pipeline latency in clocks of the decision path (from the RTL), description
set blocks {
    discriminator      discriminator.v      3  "classifier: IQ point in, state bit out"
    fire_rate_detector fire_rate_detector.v -  "drift monitor"
    recentre           recentre.v           -  "boundary re-centring"
    attribution        attribution.v        -  "readout-vs-physical attribution"
}
set xdc [file join $out clk.xdc]
set fh [open $xdc w]; puts $fh "create_clock -period 10.000 -name clk \[get_ports clk\]"; close $fh

proc used {u name} {
    if {[regexp "\\|\\s*$name\\s*\\|\\s*(\[0-9.\]+)" $u -> n]} { return $n }
    return "?"
}
# 7-series reports say "Slice LUTs" / "Slice Registers", UltraScale+ reports say "CLB LUTs" / "CLB Registers"
proc lut {u} { set n [used $u {Slice LUTs\*?}]; if {$n eq "?"} { set n [used $u {CLB LUTs\*?}] }; return $n }
proc reg {u} { set n [used $u {Slice Registers}]; if {$n eq "?"} { set n [used $u {CLB Registers}] }; return $n }
set rows {}
foreach {top src lat desc} $blocks {
    close_project -quiet
    create_project -in_memory -part $part
    read_verilog $src
    if {$top eq "recentre"} { read_mem sigmoid_lut.mem }
    read_xdc -mode out_of_context $xdc
    synth_design -top $top -part $part -mode out_of_context -include_dirs $rtl
    opt_design
    place_design
    route_design
    report_utilization -file [file join $out ${top}_utilization.txt]
    report_timing_summary -max_paths 5 -file [file join $out ${top}_timing.txt]
    set u   [report_utilization -return_string]
    set wns [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
    set whs [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
    set fmax [format %.1f [expr {1000.0 / (10.0 - $wns)}]]
    set l [list $top [lut $u] [reg $u] [used $u DSPs] [used $u {Block RAM Tile}] $wns $whs $fmax $lat $desc]
    lappend rows $l
    puts "RESULT $l"
}
set fh [open [file join $out blocks_summary.txt] w]
puts $fh "out-of-context place and route, $part, 100 MHz clock, Vivado [version -short]"
puts $fh "block | LUT | FF | DSP | BRAM tiles | WNS (ns) | WHS (ns) | Fmax reg-to-reg (MHz) | decision latency (clocks) | role"
foreach l $rows { puts $fh [join $l " | "]; puts "RESULT [join $l { | }]" }
close $fh
puts "RESULT wrote [file join $out blocks_summary.txt]"
