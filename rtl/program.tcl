# program.tcl -- load a bitstream into the Arty A7-100T over USB (JTAG). The FPGA keeps it until power is removed.
#     vivado -mode batch -source rtl/program.tcl                                         build/board_100mhz/board_top.bit
#     vivado -mode batch -source rtl/program.tcl -tclargs build/board_50mhz/board_top.bit
set root [file dirname [file dirname [file normalize [info script]]]]
set bit  [expr {[llength $argv] ? [file normalize [lindex $argv 0]] : [file join $root build board_100mhz board_top.bit]}]
if {![file exists $bit]} { puts "PROGRAM ERROR: $bit not found"; exit 1 }
open_hw_manager
connect_hw_server
open_hw_target
set devs [get_hw_devices]
set dev  [lindex [get_hw_devices xc7a100t*] 0]
if {$dev eq ""} { puts "PROGRAM ERROR: no xc7a100t on the cable; devices found: $devs (an xc7a35t means an Arty A7-35T)"; exit 1 }
current_hw_device $dev
refresh_hw_device -update_hw_probes false $dev
set_property PROGRAM.FILE $bit $dev
program_hw_devices $dev
puts "RESULT programmed $dev with $bit"
close_hw_manager
