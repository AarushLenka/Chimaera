# Diagnostic only. Preserve failure; never continue a flow through congestion.
set root /home/aarushlenka/GitRepos/Chimaera
set trial $root/runs/cmos5l-load-isolation-decap-slots-20261017
set output $trial/congestion-diagnostic-official
file mkdir $output
set_thread_count 12
set ::env(_TCL_ENV_IN) $trial/01-openroad-globalrouting/_env.tcl
source $::env(_TCL_ENV_IN)
set ::env(SCRIPTS_DIR) /nix/store/6a08ghhhzl5a07nr0ly762yh1ah6m5bj-python3-3.13.13-env/lib/python3.13/site-packages/librelane/scripts
set ::env(_SDC_IN) $::env(FALLBACK_SDC)
set index 0
foreach corner $::env(PNR_CORNERS) {
    set ::env(_LIB_CORNER_$index) [list $corner {*}[dict get $::env(CELL_LIBS) $corner]]
    incr index
}
set exclude [open $::env(PNR_EXCLUDED_CELL_FILE) r]
set ::env(_PNR_EXCLUDED_CELLS) [read $exclude]
close $exclude
source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb
source $::env(SCRIPTS_DIR)/openroad/common/dpl_cell_pad.tcl
set_propagated_clock [all_clocks]
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
set_macro_extension $::env(GRT_MACRO_EXTENSION)
set rc [catch {global_route -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -congestion_report_file $output/congestion.rpt -verbose} message]
puts "DIAGNOSTIC_GRT_EXIT $rc: $message"
set f [open $output/result.txt w]
puts $f "diagnostic_only: exit=$rc, message=$message, allow_congestion=false"
close $f
if {$rc == 0} {error "Unexpected non-reproduction; compare official environment before reuse"}
puts "Congestion result remains failed; no flow continuation or signoff output is accepted."
