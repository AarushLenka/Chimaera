# ECO on the pre-route database using the extracted parasitics of a finished
# route of the *same* netlist and placement.
#
# Why this shape:
#   * runs/g4-repair reached detailed routing with the post-GRT design repair on,
#     but that repair judged slew on global-route estimates. After detailed
#     routing the slow corner still had 307 slew and 27/23/26 cap violations.
#   * runs/g4-eco proved that rerouting an already-routed database is invalid:
#     the retained wires fought the regenerated routes (181k violations at
#     iteration 0, rising).
#   * runs/g4-repair/07-openroad-stamidpnr-3 is the same design *before* any
#     detailed route exists, and runs/g4-repair/18-openroad-rcx has the extracted
#     SPEF for exactly that netlist and placement. So the repair can be driven by
#     real parasitics while the database is still wireless, and the rerun can
#     regenerate guides from scratch.
#
# Order of operations: repair_design on real parasitics, then one explicit pass
# for what it leaves (upsize where a stronger family cell exists, otherwise split
# at the driver/load midpoint), then legalize. Timing is judged only after the
# reroute is extracted again.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/g4-repair/06-openroad-resizertimingpostgrt/tt_um_chimaera.odb
set sdc    /work/scoping/8x4/runs/g4-repair/06-openroad-resizertimingpostgrt/tt_um_chimaera.sdc
set spef   /work/scoping/8x4/runs/g4-repair/18-openroad-rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set outdir /work/scoping/8x4/runs/eco-pre-route2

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

proc sane_origin {origin} {
  if {$origin == ""} { return 0 }
  set x [lindex $origin 0]
  set y [lindex $origin 1]
  return [expr {$x > 0 && $y > 0 && $x < 5000000 && $y < 5000000}]
}

set baseline $outdir/report.before
dump $baseline
puts "ECO_INPUT_ROWS [llength [violators $baseline]]"

# Repair against the extracted parasitics. The margins are percentages of the
# library limit, so 30 means "target 70% of the limit" and leaves room for the
# detailed-route detours that the estimate cannot see.
puts "ECO_REPAIR_DESIGN"
repair_design -slew_margin 30 -cap_margin 20 -max_utilization 85 -verbose

set after_repair $outdir/report.after-repair
dump $after_repair
puts "ECO_REPAIRED_ROWS [llength [violators $after_repair]]"

set residual [violators $after_repair]
set nets [dict create]
foreach {check pin limit observed} $residual {
  set net [get_nets -of_objects [get_pins $pin] -quiet]
  if {$net == ""} { continue }
  set name [get_full_name $net]
  if {![dict exists $nets $name]} { dict set nets $name [list] }
  dict set nets $name [linsert [dict get $nets $name] end $check]
}
puts "ECO_DISTINCT_NETS [dict size $nets]"

set index 0
set upsized 0
set split 0
dict for {name checks} $nets {
  set net [get_nets $name]
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  if {$driver == ""} { continue }
  set driver_cell [get_cells -of_objects $driver -quiet]
  set master [get_property $driver_cell ref_name]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  if {[llength $loads] == 0} { continue }

  set new [stronger $master]
  if {$new != "" && [lsearch -exact $checks cap] < 0} {
    puts "ECO_UPSIZE $name $master -> $new"
    replace_cell $driver_cell $new
    incr upsized
    continue
  }

  set driver_origin [inst_origin $driver_cell]
  if {![sane_origin $driver_origin]} { continue }
  set move [list]
  set count [llength $loads]
  if {[lsearch -exact $checks cap] >= 0} {
    for {set i 0} {$i < $count / 2} {incr i} { lappend move [lindex $loads $i] }
    set buffer sg13cmos5l_buf_4
  } else {
    set move $loads
    set buffer sg13cmos5l_buf_2
  }
  if {[llength $move] == 0} { continue }

  set sum_x 0
  set sum_y 0
  set placed 0
  foreach load $move {
    set origin [inst_origin [get_cells -of_objects $load -quiet]]
    if {![sane_origin $origin]} { continue }
    incr sum_x [lindex $origin 0]
    incr sum_y [lindex $origin 1]
    incr placed
  }
  if {$placed == 0} { continue }
  set x [expr {([lindex $driver_origin 0] + $sum_x / $placed) / 2}]
  set y [expr {([lindex $driver_origin 1] + $sum_y / $placed) / 2}]

  puts [format "ECO_SPLIT %s checks=%s master=%s move=%d/%d buffer=%s at=%d,%d" \
      $name $checks $master [llength $move] $count $buffer $x $y]
  incr index
  insert_buffer -net $net -load_pins $move -buffer_cell $buffer \
      -location [list $x $y] -buffer_name eco_buf_$index -net_name eco_net_$index
  incr split
}
puts "ECO_APPLIED upsized=$upsized split=$split"

detailed_placement
check_placement
set final $outdir/report.after-eco
set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144
dump $final
puts "ECO_FINAL_ROWS [llength [violators $final]]"
report_design_area
write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts "ECO_DONE"
