# Single-round ECO that produces the database to reroute for the 8x4 package.
#
# History: eco-close.tcl cleared capacitance and cut slew 53 -> 12 but placed
# its buffers without coordinates; eco-close2.tcl placed them at the
# driver/load midpoint but kept iterating against the *original* SPEF, whose
# segment capacitances still describe the pre-split wires, so every round
# "re-found" the same violations and chained buffers one after another. A split
# can only be judged after rerouting and re-extraction.
#
# This script therefore applies exactly one pass, on the repaired database:
#   * clock buffers whose output capacitance exceeds the buffer limit are sized
#     up one step (the resizer skips clock nets as dont_touch);
#   * each residual slew net gets one sg13cmos5l_buf_2 at the midpoint between
#     its driver and its loads.
# Everything is then reported with placement-estimated parasitics for context,
# legalized, and written out for detailed routing.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/repair-probe2/tt_um_chimaera.repaired.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/eco-close3

foreach name {in_odb sdc spef} {
  if {![file exists [set $name]]} { error "Missing input $name: [set $name]" }
}
file mkdir $outdir
foreach f [glob -nocomplain $outdir/*] { error "Refusing to overwrite $outdir/[file tail $f]" }

define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $in_odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

proc dump {path} {
  foreach corner {ss tt ff} {
    report_check_types -corner $corner -max_slew -max_capacitance -max_fanout \
        -violators -digits 6 >> $path
  }
}

proc violators {path} {
  set result [list]
  set section ""
  set channel [open $path r]
  foreach line [split [read $channel] "\n"] {
    if {[regexp {^max slew} $line]}        { set section slew; continue }
    if {[regexp {^max fanout} $line]}      { set section fanout; continue }
    if {[regexp {^max capacitance} $line]} { set section cap; continue }
    if {$section ni {slew cap}}            { continue }
    if {![regexp {^(\S+)\s+(\S+)\s+(\S+)\s+\S+\s+\(VIOLATED\)} $line -> pin limit observed]} { continue }
    if {![string is double -strict $limit] || ![string is double -strict $observed]} { continue }
    lappend result $section $pin $limit $observed
  }
  close $channel
  return $result
}

proc stronger {master} {
  array set ladder [list \
      sg13cmos5l_buf_1  sg13cmos5l_buf_2 \
      sg13cmos5l_buf_2  sg13cmos5l_buf_4 \
      sg13cmos5l_buf_4  sg13cmos5l_buf_8 \
      sg13cmos5l_buf_8  sg13cmos5l_buf_16 \
      sg13cmos5l_nand2_1 sg13cmos5l_nand2_2 \
      sg13cmos5l_nor2_1  sg13cmos5l_nor2_2 \
     ]
  if {[info exists ladder($master)]} { return $ladder($master) }
  return ""
}

proc inst_origin {inst} {
  set dbinst [[ord::get_db_block] findInst [get_full_name $inst]]
  if {$dbinst == "NULL"} { return "" }
  return [$dbinst getOrigin]
}

set report $outdir/report.before
dump $report
set residual [violators $report]
puts "ECO_RESIDUAL_PINS [expr {[llength $residual] / 4}]"

set cap_fixed 0
set nets [dict create]
foreach {check pin limit observed} $residual {
  if {$check eq "cap"} {
    set inst [lindex [split $pin /] 0]
    set cell [get_cells $inst -quiet]
    if {$cell == ""} { continue }
    set new [stronger [get_property $cell ref_name]]
    if {$new == ""} { continue }
    puts "ECO_CAP $inst [get_property $cell ref_name] -> $new cap=$observed limit=$limit"
    replace_cell $inst $new
    incr cap_fixed
    continue
  }
  set net [get_nets -of_objects [get_pins $pin] -quiet]
  if {$net == ""} { continue }
  set name [get_full_name $net]
  if {![dict exists $nets $name]} { dict set nets $name [list] }
  dict set nets $name [linsert [dict get $nets $name] end $pin]
}

set index 0
set slew_fixed 0
dict for {name pins} $nets {
  set net [get_nets $name]
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  if {$driver == ""} { continue }
  set driver_cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  if {[llength $loads] == 0} { continue }

  set sum_x 0
  set sum_y 0
  set count 0
  foreach load $loads {
    set origin [inst_origin [get_cells -of_objects $load -quiet]]
    if {$origin == ""} { continue }
    incr sum_x [lindex $origin 0]
    incr sum_y [lindex $origin 1]
    incr count
  }
  if {$count == 0} { continue }
  set driver_origin [inst_origin $driver_cell]
  if {$driver_origin == ""} { continue }
  set x [expr {([lindex $driver_origin 0] + $sum_x / $count) / 2}]
  set y [expr {([lindex $driver_origin 1] + $sum_y / $count) / 2}]

  puts [format "ECO_SLEW %s driver=%s master=%s loads=%d pins=%s at=%d,%d" \
      $name [get_full_name $driver] [get_property $driver_cell ref_name] \
      [llength $loads] $pins $x $y]
  incr index
  insert_buffer -net $net -load_pins $loads -buffer_cell sg13cmos5l_buf_2 \
      -location [list $x $y] -buffer_name eco_slew_buf_$index -net_name eco_slew_net_$index
  incr slew_fixed
}
puts "ECO_APPLIED slew_nets=$slew_fixed cap_cells=$cap_fixed"

# Context only: placement-estimated parasitics do not include detailed-route
# detours, so they understate the real wire.
set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144
estimate_parasitics -placement
set estimate $outdir/report.estimated
dump $estimate
puts "ECO_ESTIMATED_PINS [expr {[llength [violators $estimate]] / 4}]"

detailed_placement
check_placement
report_design_area
write_db $outdir/tt_um_chimaera.eco.odb
puts "ECO_DONE"
