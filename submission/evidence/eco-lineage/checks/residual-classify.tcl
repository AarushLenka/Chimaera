# Identify the surviving slow-corner slew / capacitance violations on the routed
# 8x4 database. Read-only: no repair, no writes to the run directory.
set_thread_count 10

set run  /work/scoping/8x4/runs/g2-fanout8
set spef /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set odb  $run/84-openroad-detailedrouting/tt_um_chimaera.odb
set sdc  $run/84-openroad-detailedrouting/tt_um_chimaera.sdc

define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

set slew_pins {
  _40589_/B _30838_/B ANTENNA_172/A _30837_/Y
  _31768_/B _31683_/Y fanout17541/A ANTENNA_192/A
  _53350_/B _53147_/Y fanout17538/A
  _50036_/B _50003_/B _49919_/B _49886_/B
}
set cap_pins { fanout4862/X fanout4816/X fanout4833/X fanout4731/X }

proc describe {pins kind} {
  foreach p $pins {
    set pin [get_pins $p -quiet]
    if {$pin == ""} { puts "$kind $p NOT_FOUND"; continue }
    set cell [get_cells -of_objects $pin -quiet]
    set net  [get_nets -of_objects $pin -quiet]
    set drv  [get_pins -of_objects $net -quiet -filter "direction==output"]
    set drv_cell [get_cells -of_objects $drv -quiet]
    set sinks [llength [get_pins -of_objects $net -quiet -filter "direction==input"]]
    puts [format "%s %s master=%s net=%s sinks=%d driver=%s driver_master=%s" \
        $kind $p [get_property $cell ref_name] [get_full_name $net] $sinks \
        [get_full_name $drv] [get_property $drv_cell ref_name]]
  }
}

describe $slew_pins SLEW
describe $cap_pins CAP

# Clock buffers carry the CTS naming convention; count them for context.
puts "CLOCK_NETS [llength [get_nets -quiet *_clk*]]"
foreach p {_40589_ _30837_ _30838_ fanout17541 fanout4862} {
  set c [get_cells $p -quiet]
  if {$c == ""} { continue }
  puts [format "CELL %s master=%s clock=%s dont_touch=%s" $p \
      [get_property $c ref_name] \
      [get_property $c is_clock] \
      [get_property $c dont_touch]]
}
puts "PROBE3_DONE"
