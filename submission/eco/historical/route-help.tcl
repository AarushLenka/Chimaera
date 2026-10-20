foreach command {detailed_route detailed_route_debug check_drc repair_pdn_vias set_nets_to_route global_route read_guides write_guides} {
    puts "COMMAND $command"
    if {[llength [info commands $command]]} {help $command} else {puts "unavailable"}
}
puts "DRT COMMANDS [info commands drt::*]"
foreach command {drt::check_drc drt::step_dr} {
    puts "BODY $command"
    if {[llength [info procs $command]]} {puts [info body $command]}
}
