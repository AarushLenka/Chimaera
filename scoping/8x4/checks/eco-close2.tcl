# Second pass at the post-route residual on the routed 8x4 database.
#
# The first pass (eco-close.tcl) cleared capacitance by sizing the clock buffers
# up and cut the slew residual from 53 to 12, but it inserted buffers without a
# location, so repair_design placed them next to the loads and the long wire
# simply moved from the driver to the new buffer input. The reported slew was
# unchanged at the driver, just paired with a new buffer pin.
#
# This pass places each new buffer at the midpoint of the driver and its loads,
# so every round roughly halves the wire and the slew actually falls.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/repair-probe2/tt_um_chimaera.repaired.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/eco-close2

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
  set block [ord::get_db_block]
  set dbinst [$block findInst [get_full_name $inst]]
  if {$dbinst == "NULL"} { return "" }
  return [$dbinst getOrigin]
}

set ::eco_index 0
set ::block [ord::get_db_block]
set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144

puts "ECO_LEGALIZE_INPUT"
detailed_placement
check_placement

set report $outdir/report.round0
dump $report

foreach round {1 2 3 4 5 6} {
  set residual [violators $report]
  if {[llength $residual] == 0} {
    puts "ECO_ROUND_$round NOTHING_LEFT"
    break
  }

  set nets [dict create]
  set cap_fixed 0
  foreach {check pin limit observed} $residual {
    if {$check eq "cap"} {
      set inst [lindex [split $pin /] 0]
      set cell [get_cells $inst -quiet]
      if {$cell == ""} { continue }
      set new [stronger [get_property $cell ref_name]]
      if {$new == ""} { continue }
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

  set slew_fixed 0
  dict for {name pins} $nets {
    set net [get_nets $name]
    set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
    if {$driver == ""} { continue }
    set driver_cell [get_cells -of_objects $driver -quiet]
    set master [get_property $driver_cell ref_name]

    # Case 1: a stronger driver exists and only the driver pin violates.
    set new [stronger $master]
    if {$new != "" && [llength $pins] <= 1} {
      replace_cell $driver_cell $new
      continue
    }

    # Case 2: split the net at the midpoint between driver and loads.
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

    puts "ECO_SPLIT $name loads=$count at=$x,$y"
    incr ::eco_index
    insert_buffer -net $net -load_pins $loads -buffer_cell sg13cmos5l_buf_2 \
        -location [list $x $y] \
        -buffer_name eco_slew_buf_$::eco_index -net_name eco_slew_net_$::eco_index
    incr slew_fixed
  }

  puts "ECO_ROUND_$round slew_nets=$slew_fixed cap_cells=$cap_fixed"
  detailed_placement
  check_placement
  set report $outdir/report.round$round
  dump $report
}

report_design_area
puts "ECO_FINAL [file tail $report]"
write_db $outdir/tt_um_chimaera.eco.odb
puts "ECO_DONE"
