# Bounded repair screen for the 8x4 fanout-8 build. Screen only, never signoff.
#
# Reads the routed 8x4 database plus the extracted SPEF, tightens the transition
# and capacitance limits only on pins that already violate them, and runs up to
# three repair_design rounds. Newly inserted cells have no extracted parasitics,
# so the post-repair counts are an estimate. Any result from here has to be
# rerouted, re-extracted and re-signed off before it can be quoted as measured.
#
# Round 1 tightens to 60% / 70% of the pin's own reported limit. Later rounds
# step down to 80% of the slew/cap the residual pin currently shows, so the
# target always moves below the value that was actually observed.
set_thread_count 10

set run   /work/scoping/8x4/runs/g2-fanout8
set spef  /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs  /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set odb   $run/84-openroad-detailedrouting/tt_um_chimaera.odb
set sdc   $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set out   /work/scoping/8x4/runs/repair-screen/report

foreach name {odb sdc spef} {
  if {![file exists [set $name]]} { error "Missing input $name: [set $name]" }
}

# Slow corner first: it is the only corner with slew violators.
define_corners ss tt ff
read_liberty -corner ss $libs/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_liberty -corner tt $libs/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_liberty -corner ff $libs/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
read_db $odb
read_sdc $sdc
foreach corner {ss tt ff} { read_spef -corner $corner $spef }
set_propagated_clock [all_clocks]

foreach suffix {before r1 r2 r3} {
  if {[file exists "$out.$suffix"]} { error "Refusing to overwrite $out.$suffix" }
}

proc counts {suffix} {
  global out
  foreach corner {ss tt ff} {
    report_check_types -corner $corner -max_slew -max_capacitance -max_fanout \
        -violators -digits 6 >> "$out.$suffix"
  }
}

# Returns a flat list of {check pin limit observed} for the pins still violating.
# The pins are read back from the report rather than re-queried, because the
# per-pin sta::max_*_check_slack queries resolve against one fixed corner, which
# is the fast one here and has no slew violations at all.
proc violators {suffix} {
  global out
  set result [list]
  set section ""
  set channel [open "$out.$suffix" r]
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

counts before
set previous before
foreach round {1 2 3} {
  set residual [violators $previous]
  if {[llength $residual] == 0} {
    puts "ROUND_$round SKIPPED_NOTHING_LEFT"
    break
  }
  set slew_pins 0
  set cap_pins 0
  foreach {check pin limit observed} $residual {
    if {$round == 1} {
      if {$check eq "slew"} {
        set target [expr {0.6 * $limit}]
      } else {
        set target [expr {0.7 * $limit}]
      }
    } else {
      set target [expr {0.8 * $observed}]
    }
    if {$check eq "slew"} {
      set_max_transition $target $pin
      incr slew_pins
    } else {
      set_max_capacitance $target $pin
      incr cap_pins
    }
  }
  puts "ROUND_$round TIGHTENED slew $slew_pins cap $cap_pins"
  # Give the cells repair_design inserts an RC estimate; existing nets keep SPEF.
  set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
  set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144
  repair_design -max_utilization 85 -verbose
  report_design_area
  counts "r$round"
  set previous "r$round"
}
puts "SCREEN_DONE"
