source /home/aarushlenka/GitRepos/Chimaera/.local-cmos5l/extracted-common-20261017.tcl
set output $root/.local-cmos5l/extracted-reproduction-20261017.rpt
if {[file exists $output]} {error "Refusing to overwrite $output"}
foreach corner {nom_fast_1p32V_m40C nom_slow_1p08V_125C nom_typ_1p20V_25C} {
    puts "BASELINE $corner setup=[sta::worst_slack -corner $corner -max] hold=[sta::worst_slack -corner $corner -min]"
    report_checks -corner $corner -path_delay min_max -fields {slew cap fanout input net} -format full_clock_expanded -digits 6 >> $output
    report_check_types -corner $corner -max_slew -max_capacitance -violators -digits 6 >> $output
}
foreach cmd {insert_buffer resize repair_design repair_timing detailed_placement global_route set_wire_rc estimate_parasitics} {help $cmd}
puts "REPRODUCTION_COMPLETE"
