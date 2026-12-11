# Deterministic ECO that produces the database to reroute for the 8x4 package.
#
# Lessons that shaped this script:
#   * repair_design with -slew_margin 0.5 (runs/repair-probe2) already clears
#     fanout and most slew: 466 -> 26 violating rows.
#   * Iterating repairs against the original SPEF is meaningless: the SPEF
#     segment capacitances still describe the pre-ECO wires, so eco-close2
#     chased the same six nets for six rounds and only chained buffers.
#   * Library default_max_capacitance is 0.3 pF for every cell, so sizing a
#     buffer up does not raise its limit; a capacitance violation is removed by
#     taking load off the net.
#
# One pass over distinct offending nets: upsize the driver where a stronger
# cell of the same family exists, otherwise insert one buffer at the midpoint
# between driver and load. No timing claim is made here; only a reroute,
# re-extraction and signoff STA can make one.
set_thread_count 10

# Paths default to the routed database the ECO was developed against. Pass
# IN_ODB / IN_SDC / OUTDIR to apply the same ECO to the pre-route database
# (see the reroute note below).
set in_odb /work/scoping/8x4/runs/repair-probe2/tt_um_chimaera.repaired.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/eco-close5
foreach env_name {IN_ODB IN_SDC OUTDIR} {
  if {[info exists ::env($env_name)]} {
    switch $env_name {
      IN_ODB { set in_odb $::env(IN_ODB) }
      IN_SDC { set sdc $::env(IN_SDC) }
      OUTDIR { set outdir $::env(OUTDIR) }
    }
  }
}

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
# The extracted parasitics are used to choose which nets to act on, never to
# claim an improved number.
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

# A cell without a real location would drag the midpoint off the die.
proc sane_origin {origin} {
  if {$origin == ""} { return 0 }
  set x [lindex $origin 0]
  set y [lindex $origin 1]
  return [expr {$x > 0 && $y > 0 && $x < 5000000 && $y < 5000000}]
}

set baseline $outdir/report.before
dump $baseline
set residual [violators $baseline]
puts "ECO_RESIDUAL_ROWS [llength $residual]"

# One entry per net: {check pin}. A net can violate slew and capacitance at once.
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

  # Sizing up fixes slew without adding a stage, and is what the resizer would
  # have done had it evaluated the slow corner. It cannot fix capacitance,
  # because the limit is the library-wide 0.3 pF.
  set new [stronger $master]
  if {$new != "" && [lsearch -exact $checks cap] < 0} {
    puts "ECO_UPSIZE $name $master -> $new driver=[get_full_name $driver]"
    replace_cell $driver_cell $new
    incr upsized
    continue
  }

  # Otherwise split the net at the midpoint between driver and loads.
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
report_design_area
write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts "ECO_DONE"
