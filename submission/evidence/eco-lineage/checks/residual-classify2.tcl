# Read-only detail on the twelve pins that survived six ECO rounds.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/eco-close2/tt_um_chimaera.eco.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc

define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $in_odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

# Pins from report.round6 of the same run.
set pins {
  _32946_/Y eco_slew_buf_2417580/A
  _54147_/Y eco_slew_buf_2517581/A
  _53901_/Y eco_slew_buf_2617582/A
  _52901_/Y eco_slew_buf_2717583/A
  _30837_/Y eco_slew_buf_2817584/A
  _06370_/A
}
set seen [list]
foreach p $pins {
  set pin [get_pins $p -quiet]
  if {$pin == ""} { puts "PIN $p NOT_FOUND"; continue }
  set net [get_nets -of_objects $pin -quiet]
  set name [get_full_name $net]
  if {$name in $seen} { continue }
  lappend seen $name
  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  set cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  puts [format "NET %s driver=%s master=%s loads=%d" \
      $name [get_full_name $driver] [get_property $cell ref_name] [llength $loads]]
  foreach load $loads {
    set lc [get_cells -of_objects $load -quiet]
    puts [format "   load %s master=%s" [get_full_name $load] [get_property $lc ref_name]]
  }
}
puts "CLASSIFY2_DONE"
