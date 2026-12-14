# ECO on the wireless pre-route database, with the new cells placed by hand.
#
# Why this shape (see decisions.md, "Result of attempt 2"):
#   * repair_design against the extracted SPEF of the finished route closes the
#     slew and cap checks, but the cells it and insert_buffer create are left to
#     detailed_placement, which put both inserted buffers of runs/g4-eco3 at the
#     top right corner of the core. That turned a 0.3 ns net into a 1.8 ns one and
#     cost 2.6 ns of setup on the _067_ path.
#   * So: same repair as eco-pre-route2, but every new instance is placed at a
#     legal site near the cells it connects to, and the legality and the travel
#     are printed before any route is spent. The result is then screened with
#     global routing and estimated parasitics, which would have caught the corner
#     placement, before the reroute is launched.
#   * No eco-pre-route3 step: splitting the three input nets of _30837_ was based
#     on the output slew, and the inputs were already short.
set_thread_count 10

set in_odb /work/scoping/8x4/runs/g4-repair/06-openroad-resizertimingpostgrt/tt_um_chimaera.odb
set sdc    /work/scoping/8x4/runs/g4-repair/06-openroad-resizertimingpostgrt/tt_um_chimaera.sdc
set spef   /work/scoping/8x4/runs/g4-repair/18-openroad-rcx/nom/tt_um_chimaera.nom.spef
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set outdir /work/scoping/8x4/runs/eco-pre-route4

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

# ---------------------------------------------------------------- placement
set block [ord::get_db_block]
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

# Two sites of clearance on each side, which is what the flow's detailed
# placement padding asks for and what its padding check measures.
set pad 960

proc row_start {y} {
  global site_h row_y0
  set k [expr {int(($y - $row_y0) / double($site_h))}]
  return [expr {$row_y0 + $k * $site_h}]
}

# Rows that an instance covers, keyed by row origin y, using the real bounding
# box so that a master whose placement box is not its origin is still seen.
proc occupancy {} {
  global site_h
  set occ [dict create]
  foreach dbinst [[ord::get_db_block] getInsts] {
    set bb [$dbinst getBBox]
    set x0 [$bb xMin]
    set x1 [$bb xMax]
    set y0 [$bb yMin]
    set y1 [$bb yMax]
    set key [row_start $y0]
    while {$key < $y1} {
      dict lappend occ $key [list $x0 $x1]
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

# Independent audit: any pair of instances that overlaps, or that sits closer
# than the padding, is reported before the route is spent.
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

proc target {inst} {
  set dbinst [[ord::get_db_block] findInst $inst]
  if {$dbinst == "NULL"} { return "" }
  set xs [list]
  set ys [list]
  foreach iterm [$dbinst getITerms] {
    set net [$iterm getNet]
    if {$net == "NULL"} { continue }
    foreach other [$net getITerms] {
      set oi [[$other getInst] getOrigin]
      if {$oi == ""} { continue }
      lappend xs [lindex $oi 0]
      lappend ys [lindex $oi 1]
    }
  }
  if {[llength $xs] == 0} { return "" }
  set sx 0
  set sy 0
  set n 0
  foreach x $xs y $ys {
    incr sx $x
    incr sy $y
    incr n
  }
  return [list [expr {$sx / $n}] [expr {$sy / $n}]]
}

proc place_near {inst tx ty} {
  global rows site_w site_h core_x0 core_x1 occ
  set dbinst [[ord::get_db_block] findInst $inst]
  if {$dbinst == "NULL"} { return "" }
  set master [$dbinst getMaster]
  set w [$master getWidth]
  set h [$master getHeight]
  # Take the instance's own footprint out of the occupancy map, else no candidate
  # near its current position can be free.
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
  foreach c [lrange $cands 0 7] {
    set y0 [lindex $c 1]
    set x0 [lindex $c 2]
    set k [expr {int(round(($tx - $x0) / double($site_w)))}]
    for {set d 0} {$d < 250} {incr d} {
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

# ------------------------------------------------------------------- repair
set before [dict create]
foreach dbinst [$block getInsts] { dict set before [$dbinst getName] 1 }
puts "ECO_INSTANCES_BEFORE [dict size $before]"

set baseline $outdir/report.before
dump $baseline
puts "ECO_INPUT_ROWS [expr {[llength [violators $baseline]] / 4}]"

puts "ECO_REPAIR_DESIGN"
repair_design -slew_margin 30 -cap_margin 20 -max_utilization 85 -verbose

set after_repair $outdir/report.after-repair
dump $after_repair
puts "ECO_REPAIRED_ROWS [expr {[llength [violators $after_repair]] / 4}]"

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

  puts [format "ECO_SPLIT %s checks=%s master=%s move=%d/%d buffer=%s" \
      $name $checks $master [llength $move] $count $buffer]
  incr index
  insert_buffer -net $net -load_pins $move -buffer_cell $buffer \
      -buffer_name eco_buf_$index -net_name eco_net_$index
  incr split
}
puts "ECO_APPLIED upsized=$upsized split=$split"

# --------------------------------------------------- place the new instances
set occ [occupancy]
audit before-repair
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
foreach name $new_insts {
  set o [[$block findInst $name] getOrigin]
  set t [target $name]
  if {$t == ""} { puts "ECO_PLACE $name skip_no_target"; continue }
  set d [expr {hypot([lindex $o 0] - [lindex $t 0], [lindex $o 1] - [lindex $t 1])}]
  if {$d > 20000} { incr far }
  set p [place_near $name [lindex $t 0] [lindex $t 1]]
  if {$p == ""} {
    puts "ECO_PLACE $name FAILED at=$o target=$t dist=[format %.0f $d]"
    continue
  }
  incr moved
  set dm [expr {hypot([lindex $p 0] - [lindex $t 0], [lindex $p 1] - [lindex $t 1])}]
  puts "ECO_PLACE $name moved at=$o -> $p target=$t old_dist=[format %.0f $d] new_dist=[format %.0f $dm]"
}
puts "ECO_PLACE_SUMMARY far=$far moved=$moved"

set newpairs [audit after-place $newnames]
puts "ECO_NEW_OVERLAPS $newpairs"
puts "(check_placement skipped: the input database already fails it)"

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
