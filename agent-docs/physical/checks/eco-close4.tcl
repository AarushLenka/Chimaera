# Deterministic ECO that produces the database to reroute for the 8x4 package.
#
# Lessons that shaped this script:
#   * repair_design with -slew_margin 0.5 (runs/repair-probe2) already clears
#     fanout and most slew: 466 -> 26 rows.
#   * Iterating repairs against the original SPEF is meaningless, because the
#     SPEF segment capacitances still describe the pre-ECO wires: eco-close2
#     chased the same six nets for six rounds and only chained buffers.
#   * Library default_max_capacitance is 0.3 pF for every cell, so sizing a
#     clock buffer up does not raise its limit; the capacitance violation has
#     to be removed by reducing the load on the net.
#
# So: one pass, two actions per distinct offending net, then write the database
# for detailed routing. No timing claim is made here.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/repair-probe2/tt_um_chimaera.repaired.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/eco-close4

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
# Baseline selection needs the extracted parasitics; they are only used to
# choose which nets to act on, never to claim an improved number.
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

# Describe the database as it arrives, using the extracted SPEF, purely as the
# baseline record for this ECO.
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

proc inst_origin {inst} {
  set dbinst [[ord::get_db_block] findInst [get_full_name $inst]]
  if {$dbinst == "NULL"} { return "" }
  return [$dbinst getOrigin]
}

# Insert one buffer on $net at the midpoint between its driver and the given
# loads, and re-parent those loads onto the new buffer.
# Guard: a cell without a real location would otherwise drag the midpoint off
# the die (and off the legal placement grid).
proc sane_origin {origin} {
  if {$origin == ""} { return 0 }
  set x [lindex $origin 0]
  set y [lindex $origin 1]
  return [expr {$x > 0 && $y > 0 && $x < 5000000 && $y < 5000000}]
}

proc split_net {net driver_cell loads buffer_cell tag index} {
  if {[llength $loads] < 2} { return 0 }
  set sum_x 0
  set sum_y 0
  set count 0
  foreach load $loads {
    set origin [inst_origin [get_cells -of_objects $load -quiet]]
    if {![sane_origin $origin]} { continue }
    incr sum_x [lindex $origin 0]
    incr sum_y [lindex $origin 1]
    incr count
  }
  if {$count == 0} { return 0 }
  set driver_origin [inst_origin $driver_cell]
  if {![sane_origin $driver_origin]} { return 0 }
  set x [expr {([lindex $driver_origin 0] + $sum_x / $count) / 2}]
  set y [expr {([lindex $driver_origin 1] + $sum_y / $count) / 2}]

  puts [format "ECO_SPLIT_%s %s driver=%s master=%s loads=%d buffer=%s at=%d,%d" \
      $tag [get_full_name $net] [get_full_name [get_pins -of_objects $net -quiet \
      -filter "direction==output"]] [get_property $driver_cell ref_name] \
      [llength $loads] $buffer_cell $x $y]
  insert_buffer -net $net -load_pins $loads -buffer_cell $buffer_cell \
      -location [list $x $y] \
      -buffer_name eco_${tag}_$index -net_name eco_${tag}_net_$index
  return 1
}

set baseline $outdir/report.before
dump $baseline
set residual [violators $baseline]
puts "ECO_RESIDUAL_PINS [expr {[llength $residual] / 4}]"

# Distinct pins, first violation only (three corners repeat the same pin).
set cap_nets [dict create]
set slew_nets [dict create]
foreach {check pin limit observed} $residual {
  set net [get_nets -of_objects [get_pins $pin] -quiet]
  if {$net == ""} { continue }
  set name [get_full_name $net]
  if {$check eq "cap"} {
    dict set cap_nets $name $pin
  } else {
    dict set slew_nets $name $pin
  }
}
puts "ECO_DISTINCT slew_nets=[dict size $slew_nets] cap_nets=[dict size $cap_nets]"

# Clock nets: halve the load on each offending buffer output with a clock buffer.
set index 0
set clock_splits 0
dict for {name pin} $cap_nets {
  set net [get_nets $name]
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  if {$driver == ""} { continue }
  set cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  puts "ECO_CLOCK_NET $name total=[llength $loads] master=[get_property $cell ref_name]"
  set half [list]
  set count [llength $loads]
  for {set i 0} {$i < $count / 2} {incr i} {
    lappend half [lindex $loads $i]
  }
  incr index
  incr clock_splits [split_net $net $cell $half sg13cmos5l_buf_4 clock $index]
}

# Logic nets: one buffer taking every load of a net whose slew is too slow.
set index 0
set slew_splits 0
dict for {name pin} $slew_nets {
  # A net already split for capacitance would otherwise be cut twice, and the
  # second split would be computed from the freshly inserted buffer.
  if {[dict exists $cap_nets $name]} { continue }
  set net [get_nets $name]
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  if {$driver == ""} { continue }
  set cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  incr index
  incr slew_splits [split_net $net $cell $loads sg13cmos5l_buf_2 slew $index]
}
puts "ECO_APPLIED clock_splits=$clock_splits slew_splits=$slew_splits"

detailed_placement
check_placement
report_design_area
write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts "ECO_DONE"
