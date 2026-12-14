# Follow-up to eco-pre-route2: one pin still violates.
#
# _30837_/Y (sg13cmos5l_nand3_1) reports 2.709 ns against a 2.507 ns limit at the
# slow corner. Its family has no stronger cell, and its three inputs are each
# driven by sg13cmos5l_a22oi_1, which also has no stronger variant. The slew is
# therefore inherited from those inputs over long wires. Split each input net at
# its midpoint so the input slew falls, then legalize.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.odb
set sdc    /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.sdc
set spef   /work/scoping/8x4/runs/g4-repair/18-openroad-rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set outdir /work/scoping/8x4/runs/eco-pre-route3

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

proc inst_origin {inst} {
  set dbinst [[ord::get_db_block] findInst [get_full_name $inst]]
  if {$dbinst == "NULL"} { return "" }
  return [$dbinst getOrigin]
}

set index 0
foreach name {_06367_ _06368_ _06369_} {
  set net [get_nets $name -quiet]
  if {$net == ""} { puts "ECO_MISSING $name"; continue }
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  set driver_cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  if {[llength $loads] == 0} { continue }
  set dorigin [inst_origin $driver_cell]
  set lorigin [inst_origin [get_cells -of_objects [lindex $loads 0] -quiet]]
  if {$dorigin == "" || $lorigin == ""} { continue }
  set x [expr {([lindex $dorigin 0] + [lindex $lorigin 0]) / 2}]
  set y [expr {([lindex $dorigin 1] + [lindex $lorigin 1]) / 2}]
  puts "ECO_SPLIT $name driver=[get_full_name $driver] loads=[llength $loads] at=$x,$y"
  incr index
  insert_buffer -net $net -load_pins $loads -buffer_cell sg13cmos5l_buf_2 \
      -location [list $x $y] -buffer_name eco_in_buf_$index -net_name eco_in_net_$index
}

detailed_placement
check_placement
set report $outdir/report.after
dump $report
report_design_area
write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts "ECO_DONE"
