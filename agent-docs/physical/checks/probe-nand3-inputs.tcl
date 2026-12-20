# Read-only: why does _30837_/Y still violate after the ECO?
set_thread_count 10
set libs /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set odb  /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.odb
set sdc  /work/scoping/8x4/runs/eco-pre-route2/tt_um_chimaera.eco.sdc
set spef /work/scoping/8x4/runs/g4-repair/18-openroad-rcx/nom/tt_um_chimaera.nom.spef

define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

foreach pin {_30837_/A _30837_/B _30837_/C _30837_/Y} {
  set p [get_pins $pin -quiet]
  if {$p == ""} { puts "PIN $pin MISSING"; continue }
  set net [get_nets -of_objects $p -quiet]
  set drv [get_pins -of_objects $net -quiet -filter "direction==output"]
  set dc [get_cells -of_objects $drv -quiet]
  set loads [llength [get_pins -of_objects $net -quiet -filter "direction==input"]]
  puts [format "PIN %s net=%s driver=%s master=%s loads=%d" $pin \
      [get_full_name $net] [get_full_name $drv] [get_property $dc ref_name] $loads]
}
puts "PROBE_DONE"
