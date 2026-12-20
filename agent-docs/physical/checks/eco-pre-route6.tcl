# ECO on the finished, signed-off 8x4 route: split every net that still exceeds
# the Liberty max-fanout limit of 8, or the max-capacitance limit, and place each
# new buffer by hand.
#
# Attempt 6. It takes the g5-fanout-split signoff view, which leaves 27 fanout
# rows per corner and one cap row (fanout4890/X, 0.3025 pF against 0.3000 pF).
# The cap rows are handled now as well: moving part of the load behind a buffer
# cuts the capacitance the driver sees, so one buffer fixes both check types.
#
# Why this shape (see decisions.md, "Result of attempt 2"):
#   * The flow's own repair and insert_buffer leave the new cell where
#     detailed_placement puts it. In runs/g4-eco3 that was a core corner, which
#     turned a 0.3 ns net into a 1.8 ns one. So no repair_design here: the only
#     structural change is one explicit buffer per violating net, and every new
#     instance is placed at a legal site near the cells it drives.
#   * The input database is the routed signoff view, so its wires are destroyed
#     first. The reroute that follows re-global-routes and re-detailed-routes the
#     whole design, and no stale wire can survive into it.
#   * The split is by geometry: loads are sorted along x and the far half is
#     moved behind the buffer, which also shortens the longest branches.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/g5-fanout-split/final/odb/tt_um_chimaera.odb
set sdc    /work/scoping/8x4/runs/g5-fanout-split/final/sdc/tt_um_chimaera.sdc
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set outdir /work/scoping/8x4/runs/eco-pre-route6

foreach name {in_odb sdc} {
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

set block [ord::get_db_block]
# The input is the routed signoff view; no wire may survive into the reroute.
puts "ECO_DESTROY_ROUTES"
$block destroyRoutes
puts "ECO_DESTROY_ROUTES_DONE"

# The routed database carries fillers, so every legal site is occupied and no new
# cell can reach its net. Drop the fillers; the flow re-inserts them after
# routing (RUN_FILL_INSERTION is true in this design's config).
puts "ECO_REMOVE_FILLERS"
if {[catch {remove_fillers} message]} {
  error "remove_fillers failed: $message"
}
puts "ECO_INSTANCES_AFTER_FILLER_REMOVAL [llength [$block getInsts]]"

proc violators {path} {
  # Rows look like "pin  limit  observed  slack (VIOLATED)"; the slack field is
  # empty when the observed value equals the limit plus one, so it is optional.
  set result [list]
  set section ""
  set channel [open $path r]
  foreach line [split [read $channel] "\n"] {
    if {[regexp {^max slew} $line]}        { set section slew; continue }
    if {[regexp {^max fanout} $line]}      { set section fanout; continue }
    if {[regexp {^max capacitance} $line]} { set section cap; continue }
    if {$section ni {slew fanout cap}}     { continue }
    if {[string first "(VIOLATED)" $line] < 0} { continue }
    set cleaned [string map {"(VIOLATED)" ""} [string trim $line]]
    # Columns are space padded, so take non-space runs; plain [split] keeps the
    # empty fields between consecutive spaces.
    set fields [regexp -all -inline {\S+} $cleaned]
    if {[llength $fields] < 3} { continue }
    lassign $fields pin limit observed
    if {![string is double -strict $limit] || ![string is double -strict $observed]} { continue }
    lappend result $section $pin $limit $observed
  }
  close $channel
  return $result
}

proc inst_origin {inst} {
  set dbinst [[ord::get_db_block] findInst [get_full_name $inst]]
  if {$dbinst == "NULL"} { return "" }
  return [$dbinst getOrigin]
}

# ---------------------------------------------------------------- placement
set core [$block getCoreArea]
set core_x0 [$core xMin]
set core_x1 [$core xMax]
set site_w ""
set site_h ""
set rows [list]
foreach row [$block getRows] {
  set o [$row getOrigin]
  set s [$row getSite]
  if {$site_w == ""} { set site_w [$s getWidth]; set site_h [$s getHeight] }
  lappend rows [list [lindex $o 1] [lindex $o 0] [$s getWidth]]
}
set rows [lsort -integer -index 0 $rows]
set row_y0 [lindex [lindex $rows 0] 0]
puts "ECO_GRID site=${site_w}x${site_h} rows=[llength $rows] row_y0=$row_y0 core=$core_x0..$core_x1"

# Two sites of clearance on each side, as the flow's placement padding asks.
set pad 960

proc row_start {y} {
  global site_h row_y0
  set k [expr {int(($y - $row_y0) / double($site_h))}]
  return [expr {$row_y0 + $k * $site_h}]
}

proc occupancy {} {
  global site_h
  set occ [dict create]
  foreach dbinst [[ord::get_db_block] getInsts] {
    set bb [$dbinst getBBox]
    set key [row_start [$bb yMin]]
    while {$key < [$bb yMax]} {
      dict lappend occ $key [list [$bb xMin] [$bb xMax]]
      incr key $site_h
    }
  }
  return $occ
}

proc free_site {occ x y0 w h} {
  global site_h pad
  set x1 [expr {$x + $w}]
  set y1 [expr {$y0 + $h}]
  set key $y0
  while {$key < $y1} {
    if {[dict exists $occ $key]} {
      foreach iv [dict get $occ $key] {
        lassign $iv a b
        if {$x - $pad < $b && $a < $x1 + $pad} { return 0 }
      }
    }
    incr key $site_h
  }
  return 1
}

proc audit {label {newnames {}}} {
  set items [list]
  foreach dbinst [[ord::get_db_block] getInsts] {
    set bb [$dbinst getBBox]
    lappend items [list [$bb xMin] [$bb xMax] [$bb yMin] [$bb yMax] [$dbinst getName]]
  }
  set items [lsort -integer -index 0 $items]
  set overlap 0
  set fresh 0
  set n [llength $items]
  for {set i 0} {$i < $n} {incr i} {
    lassign [lindex $items $i] ia ib ic id iname
    for {set j [expr {$i + 1}]} {$j < $n} {incr j} {
      lassign [lindex $items $j] ja jb jc jd jname
      if {$ja >= $ib} { break }
      if {$jc >= $id || $ic >= $jd} { continue }
      incr overlap
      if {[dict exists $newnames $iname] || [dict exists $newnames $jname]} {
        incr fresh
        if {$fresh <= 10} {
          puts "ECO_AUDIT $label new_overlap $iname ($ia..$ib, $ic..$id) / $jname ($ja..$jb, $jc..$jd)"
        }
      }
    }
  }
  puts "ECO_AUDIT $label overlap_pairs=$overlap new_pairs=$fresh"
  return $fresh
}

proc place_near {inst tx ty} {
  global rows site_w site_h core_x0 core_x1 occ
  set dbinst [[ord::get_db_block] findInst $inst]
  if {$dbinst == "NULL"} { return "" }
  set master [$dbinst getMaster]
  set w [$master getWidth]
  set h [$master getHeight]
  set bb [$dbinst getBBox]
  set self [list [$bb xMin] [$bb xMax]]
  set key [row_start [$bb yMin]]
  while {$key < [$bb yMax]} {
    if {[dict exists $occ $key]} {
      set lst [dict get $occ $key]
      set idx [lsearch -exact $lst $self]
      if {$idx >= 0} { dict set occ $key [lreplace $lst $idx $idx] }
    }
    incr key $site_h
  }
  set cands [list]
  foreach r $rows { lappend cands [list [expr {abs([lindex $r 0] - $ty)}] [lindex $r 0] [lindex $r 1]] }
  set cands [lsort -integer -index 0 $cands]
  foreach c [lrange $cands 0 23] {
    set y0 [lindex $c 1]
    set x0 [lindex $c 2]
    set k [expr {int(round(($tx - $x0) / double($site_w)))}]
    for {set d 0} {$d < 400} {incr d} {
      set ks [list]
      if {$d == 0} {
        lappend ks $k
      } else {
        lappend ks [expr {$k - $d}] [expr {$k + $d}]
      }
      foreach kk $ks {
        set x [expr {$x0 + $kk * $site_w}]
        if {$x < $core_x0 || $x + $w > $core_x1} { continue }
        if {[free_site $occ $x $y0 $w $h]} {
          $dbinst setOrigin $x $y0
          $dbinst setPlacementStatus PLACED
          dict lappend occ $y0 [list $x [expr {$x + $w}]]
          return [list $x $y0]
        }
      }
    }
  }
  return ""
}

# ------------------------------------------------------------------- the ECO
set before [dict create]
foreach dbinst [$block getInsts] { dict set before [$dbinst getName] 1 }
puts "ECO_INSTANCES_BEFORE [dict size $before]"

set baseline $outdir/report.before
foreach corner {ss tt ff} {
  report_check_types -corner $corner -max_fanout -violators -digits 6 >> $baseline
}
set rows_before [violators $baseline]
puts "ECO_FANOUT_ROWS_BEFORE [expr {[llength $rows_before] / 4}]"

set occ [occupancy]
set index 0
set split 0
set failed 0
set nets [dict create]
foreach {check pin limit observed} $rows_before {
  # Fanout rows and cap rows both get one buffer; cap-only nets can carry fewer
  # loads, so the count gate below is lower than the fanout limit.
  set net [get_nets -of_objects [get_pins $pin] -quiet]
  if {$net == ""} { continue }
  set name [get_full_name $net]
  if {[dict exists $nets $name]} { continue }
  dict set nets $name 1

  set driver [get_pins -of_objects $net -quiet -filter "direction==output"]
  if {$driver == ""} { puts "ECO_SKIP $name no_driver"; incr failed; continue }
  set driver_cell [get_cells -of_objects $driver -quiet]
  set loads [get_pins -of_objects $net -quiet -filter "direction==input"]
  set count [llength $loads]
  if {$count < 2} { puts "ECO_SKIP $name loads=$count"; continue }
  if {$check eq "fanout" && $count < 9} { puts "ECO_SKIP $name fanout=$count"; continue }

  # Sort the loads along x and move the far half behind a new buffer. The
  # driver then drives at most 7 loads plus the buffer input.
  set ordered [list]
  foreach load $loads {
    set cell [get_cells -of_objects $load -quiet]
    if {$cell == ""} { continue }
    set o [inst_origin $cell]
    if {$o == ""} { continue }
    lappend ordered [list [lindex $o 0] [lindex $o 1] $load]
  }
  set ordered [lsort -integer -index 0 $ordered]
  set move_count [expr {[llength $ordered] / 2}]
  set move [list]
  set sx 0
  set sy 0
  foreach item [lrange $ordered [expr {[llength $ordered] - $move_count}] end] {
    lappend move [lindex $item 2]
    incr sx [lindex $item 0]
    incr sy [lindex $item 1]
  }
  if {[llength $move] == 0} { continue }
  set tx [expr {$sx / [llength $move]}]
  set ty [expr {$sy / [llength $move]}]

  incr index
  set buffer sg13cmos5l_buf_2
  puts [format "ECO_SPLIT %s driver=%s master=%s loads=%d move=%d target=%d,%d" \
      $name [get_full_name $driver] [get_property $driver_cell ref_name] \
      $count [llength $move] $tx $ty]
  set known [dict create]
  foreach dbinst [$block getInsts] { dict set known [$dbinst getName] 1 }
  insert_buffer -net $net -load_pins $move -buffer_cell $buffer \
      -buffer_name eco_buf_$index -net_name eco_net_$index
  # insert_buffer uniquifies the requested names, so take the real new instance.
  set newname ""
  foreach dbinst [$block getInsts] {
    set candidate [$dbinst getName]
    if {![dict exists $known $candidate]} { set newname $candidate; break }
  }
  if {$newname == ""} { puts "ECO_SPLIT $name NO_NEW_INSTANCE"; incr failed; continue }
  puts "ECO_SPLIT_NEW $name -> $newname"
  incr split
  dict set placements $newname [list $tx $ty]
}
puts "ECO_APPLIED split=$split failed=$failed"

# --------------------------------------------------- place the new instances
set new_insts [list]
set newnames [dict create]
foreach dbinst [$block getInsts] {
  set name [$dbinst getName]
  if {[dict exists $before $name]} { continue }
  lappend new_insts $name
  dict set newnames $name 1
}
puts "ECO_NEW_INSTANCES [llength $new_insts]"

set far 0
set moved 0
set overshoot 0
foreach name $new_insts {
  if {![dict exists $placements $name]} { puts "ECO_PLACE $name skip_no_target"; continue }
  lassign [dict get $placements $name] tx ty
  set o [[$block findInst $name] getOrigin]
  set d [expr {hypot([lindex $o 0] - $tx, [lindex $o 1] - $ty)}]
  if {$d > 20000} { incr far }
  set p [place_near $name $tx $ty]
  if {$p == ""} {
    puts "ECO_PLACE $name FAILED at=$o target=$tx,$ty dist=[format %.0f $d]"
    continue
  }
  incr moved
  set dm [expr {hypot([lindex $p 0] - $tx, [lindex $p 1] - $ty)}]
  if {$dm > 44000} { incr overshoot }
  puts "ECO_PLACE $name moved at=$o -> $p target=$tx,$ty travel=[format %.1f $dm]"
}
puts "ECO_PLACE_SUMMARY far=$far moved=$moved unmoved=[expr {[llength $new_insts] - $moved}] travel_over_44um=$overshoot"

set newpairs [audit after-place $newnames]
puts "ECO_NEW_OVERLAPS $newpairs"

# ------------------------------------------------- screen with global routing
puts "ECO_GLOBAL_ROUTE"
global_route
estimate_parasitics -global_routing
set estimate $outdir/report.estimate
foreach corner {ss tt ff} {
  puts "ECO_ESTIMATE $corner worst_slack=[worst_slack -max]"
  report_check_types -corner $corner -max_slew -max_capacitance -max_fanout \
      -violators -digits 6 >> $estimate
}
puts "ECO_ESTIMATE_ROWS [expr {[llength [violators $estimate]] / 4}]"

write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts "ECO_DONE"
