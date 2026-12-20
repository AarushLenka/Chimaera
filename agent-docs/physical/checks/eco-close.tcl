# Close the slow-corner slew / capacitance residual on the routed 8x4 database.
#
# repair_design already clears fanout and most slew, but it skips two classes:
#   * logic nets whose driver is already the strongest cell in its family
#     (sg13cmos5l_nand3_1 has no _2), so it has nothing to size up and its own
#     heuristic will not split the load;
#   * clock nets, which LibreLane marks dont_touch for the resizer, so the
#     sg13cmos5l_buf_1 outputs driving 7-10 sinks keep exceeding the buffer's
#     output capacitance limit.
#
# This script handles both explicitly: split offending loads onto a new
# sg13cmos5l_buf_2 placed by repair_design's own placer, and size the clock
# buffers up. New nets only have an RC estimate at this point, so the counts
# printed here bound the problem but do not replace post-route STA.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/repair-probe2/tt_um_chimaera.repaired.odb
set spef   /work/scoping/8x4/runs/g3-extracted-sta/rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set run    /work/scoping/8x4/runs/g2-fanout8
set sdc    $run/84-openroad-detailedrouting/tt_um_chimaera.sdc
set outdir /work/scoping/8x4/runs/eco-close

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

# Flat list of {check pin limit observed}, read back from a report written by
# dump. The per-pin sta:: queries resolve against a single corner, so the
# report text is the only corner-complete source.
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

# Stronger cell of the same family, or "" when the family tops out.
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

set ::eco_index 0

set_wire_rc -signal -resistance 0.0003894512 -capacitance 0.0000969144
set_wire_rc -clock -resistance 0.0003894512 -capacitance 0.0000969144

puts "ECO_LEGALIZE_INPUT"
detailed_placement
check_placement

set report $outdir/report.round0
dump $report

foreach round {1 2 3 4} {
  set residual [violators $report]
  if {[llength $residual] == 0} {
    puts "ECO_ROUND_$round NOTHING_LEFT"
    break
  }

  # Group slew violators by net so one buffer fixes every pin on that net.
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
    set driver_cell [get_cells -of_objects $driver -quiet]
    set master [get_property $driver_cell ref_name]

    # Case 1: a stronger driver exists for the same function.
    set new [stronger $master]
    if {$new != "" && [llength $pins] <= 1} {
      replace_cell $driver_cell $new
      continue
    }

    # Case 2: split the loads that violate onto a new buffer.
    set load_pins [list]
    foreach p $pins {
      set pin_obj [get_pins $p]
      if {[get_property $pin_obj direction] ne "input"} { continue }
      lappend load_pins $p
    }
    if {[llength $load_pins] == 0} {
      # Only the driver output violates: move half of the net's loads.
      set all [get_pins -of_objects $net -quiet -filter "direction==input"]
      set count [llength $all]
      for {set i 0} {$i < $count / 2} {incr i} {
        lappend load_pins [get_full_name [lindex $all $i]]
      }
    }
    if {[llength $load_pins] == 0} { continue }
    puts "ECO_SPLIT $name pins=$load_pins"
    # Explicit names: OpenROAD's generated-name path crashes in makeNewInstName
    # on this database.
    incr ::eco_index
    insert_buffer -net $net -load_pins $load_pins -buffer_cell sg13cmos5l_buf_2 \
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
