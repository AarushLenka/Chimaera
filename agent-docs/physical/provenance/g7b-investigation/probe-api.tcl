foreach cmd {global_route detailed_route set_nets_to_route write_guides read_guides insert_buffer repair_antennas} { help $cmd }
puts "dbWire_destruction [info commands odb::dbWire*destroy*]"
puts "dbGuide_destruction [info commands odb::dbGuide*destroy*]"
puts "dbNet_methods [info commands odb::dbNet*Guide*]"
puts "dbNet_wire [info commands odb::dbNet*Wire*]"
puts "all_net_methods [info commands odb::dbNet*Term*]"
