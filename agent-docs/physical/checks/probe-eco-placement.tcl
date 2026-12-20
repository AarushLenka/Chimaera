# Probe: where did the ECO buffers end up, and how far are they from their nets?
# Read-only. Prints one line per instance whose origin is far from the centroid of
# the instances it connects to.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.odb
set sdc    /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.sdc
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib

define_corners ss
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_db $in_odb
read_sdc $sdc

proc origin {inst} {
  set db [[ord::get_db_block] findInst $inst]
  if {$db == "NULL"} { return "" }
  return [$db getOrigin]
}

proc dist {a b} {
  expr {hypot([lindex $a 0] - [lindex $b 0], [lindex $a 1] - [lindex $b 1])}
}

# Every instance whose name starts with eco_ is one this project added.
set block [ord::get_db_block]
set bad 0
set total 0
foreach dbinst [$block getInsts] {
  set name [$dbinst getName]
  if {![string match "eco_*" $name]} { continue }
  incr total
  set inst [get_cells $name]
  set pins [get_pins -of_objects $inst]
  set o [origin $name]
  set far ""
  set far_d 0
  foreach pin $pins {
    set net [get_nets -of_objects $pin -quiet]
    if {$net == ""} { continue }
    foreach other [get_pins -of_objects $net -quiet] {
      set oi [origin [get_full_name [get_cells -of_objects $other -quiet]]]
      if {$oi == ""} { continue }
      set d [dist $o $oi]
      if {$d > $far_d} { set far_d $d; set far [get_full_name [get_cells -of_objects $other -quiet]] }
    }
  }
  puts "ECO_PLACE $name at=$o farthest=$far dist=[format %.1f $far_d]"
  if {$far_d > 60000} { incr bad }
}
puts "ECO_PLACE_TOTAL instances=$total far_over_60um=$bad"
puts "PROBE_DONE"
