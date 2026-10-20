read_db /home/aarushlenka/GitRepos/Chimaera/runs/cmos5l-m2-reserve40-20261015/07-openroad-detailedrouting/drt_iter45.odb
foreach command {detailed_route detailed_route_debug set_nets_to_route global_route repair_pdn_vias write_def drt::step_dr drt::check_drc} {
    puts "COMMAND $command"
    if {[llength [info commands $command]]} {help $command}
    if {[llength [info procs $command]]} {puts [info body $command]}
}
puts "DRT COMMANDS [info commands drt::*]"
