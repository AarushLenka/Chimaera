# Second repair probe on the routed 8x4 database. Screen only, never signoff.
#
# The first screen tightened per-pin limits and repaired fanout to zero, but the
# 27 slow-corner slew and 3-4 capacitance violations survived three rounds with
# no area change, which suggests the resizer never saw them. This probe tests
# that directly: same database, no per-pin edits, one repair_design call with a
# large -slew_margin / -cap_margin. If the counts fall, the resizer does honour
# the slow corner and the rebuild only needs a bigger margin at global route. If
# they do not move, the residual needs an explicit ECO.
set_thread_count 10

set run    /work/scoping/8x4/runs/g2-fanout8
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set odb    $run/84-openroad-detailedrouting/tt_um_chimaera.odb
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/repair-probe2

foreach name {odb sdc spef} {
  if {![file exists [set $name]]} { error "Missing input $name: [set $name]" }
}
file mkdir $outdir
foreach suffix {before after} {
  if {[file exists "$outdir/report.$suffix"]} {
    error "Refusing to overwrite $outdir/report.$suffix"
  }
}
if {[file exists "$outdir/tt_um_chimaera.repaired.odb"]} {
  error "Refusing to overwrite $outdir/tt_um_chimaera.repaired.odb"
}

define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

proc counts {path} {
  foreach corner {ss tt ff} {
    report_check_types -corner $corner -max_slew -max_capacitance -max_fanout \
        -violators -digits 6 >> $path
  }
  report_design_area
  puts "CELLS [llength [get_cells *]]"
  puts "NETS  [llength [get_nets *]]"
}

puts "PROBE_BEFORE"
counts $outdir/report.before

# Give new cells an RC estimate; routed nets keep their extracted SPEF.
set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144

puts "PROBE_REPAIR"
repair_design -slew_margin 0.5 -cap_margin 0.2 -max_utilization 85 -verbose

puts "PROBE_AFTER"
counts $outdir/report.after
write_db $outdir/tt_um_chimaera.repaired.odb
puts "PROBE_DONE"
