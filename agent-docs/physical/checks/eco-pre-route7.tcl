# g7: apply only the 17 signal-net cuts measured on g6. See the 2026-12-17
# ODB comparison in flow.md. No resizer, limit change or diode deletion.
# Each row gives driver, original net and input count, target centre in DBU
# and the exact inputs to put on the child. Keep antenna diodes with nearby
# functional loads. Cuts favour short Manhattan trees on both branches and
# reserve at least one load of headroom for subsequent antenna repair.
set plan {
  fanout2220/X {net2220 12 186890 360990 {fanout2218/A ANTENNA_571/A ANTENNA_573/A fanout2219/A ANTENNA_572/A ANTENNA_574/A}}
  fanout4827/X {net4827 12 1281300 350043 {_31124_/A _31176_/A _31278_/A _48929_/A1 ANTENNA_581/A ANTENNA_583/A}}
  _32684_/Y {_07399_ 10 919200 272632 {_32685_/B _32692_/B _32791_/B _32888_/B}}
  _31931_/Y {_07024_ 9 915312 267813 {_31932_/B _31965_/B _31998_/B _32016_/B ANTENNA_516/A}}
  _50885_/Y {_22551_ 9 822912 282217 {_51018_/B ANTENNA_521/A _51051_/B ANTENNA_379/A _51084_/B _51117_/B ANTENNA_542/A}}
  _52655_/Y {_23439_ 9 883177 277239 {_52656_/B _52689_/B _52722_/B _52740_/B}}
  _53394_/Y {_23800_ 9 901447 283736 {_53395_/B _53428_/B _53461_/B _53479_/B}}
  fanout1054/X {net1054 9 369825 274522 {_42397_/A1 _42423_/A1 fanout1053/A ANTENNA_530/A}}
  fanout1386/X {net1386 9 386730 436117 {_45665_/A1 _45744_/A1 _45770_/A1 _45796_/A1 _45822_/A1 _45848_/A1}}
  fanout1644/X {net1644 9 1279848 326592 {_34153_/A _41083_/A _41153_/A _41202_/A _41507_/A}}
  fanout17517/X {net17516 9 711408 254016 {_50757_/B ANTENNA_235/A _50790_/B ANTENNA_236/A _50856_/B}}
  fanout17521/X {net17520 9 832098 249669 {_31801_/B _31834_/B ANTENNA_6/A _31867_/B _31900_/B}}
  fanout250/X {net250 9 283542 110187 {_36012_/A2 _36101_/B1 _46210_/A2 fanout249/A ANTENNA_557/A}}
  fanout270/X {net270 9 400536 155736 {_36005_/B1 _36057_/B1 _36077_/B1 _36104_/A2 _36393_/B1}}
  fanout4114/X {net4114 9 855380 623463 {fanout4096/A ANTENNA_349/A ANTENNA_351/A fanout4099/A ANTENNA_350/A ANTENNA_352/A}}
  fanout4821/X {net4821 9 274680 432810 {_30916_/A _30968_/A _34731_/A ANTENNA_579/A}}
  fanout888/X {net888 9 638100 299092 {_35639_/B2 _35679_/A1 _35731_/B2 _35793_/B2 _35820_/A1}}
}

set_thread_count 10

set in_odb /work/scoping/8x4/runs/g6-fanout-split2/final/odb/tt_um_chimaera.odb
set sdc    /work/scoping/8x4/runs/g6-fanout-split2/final/sdc/tt_um_chimaera.sdc
set libs   /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
set outdir /work/scoping/8x4/runs/eco-pre-route7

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

# Compare the actual three live fanout reports against the complete plan
# before editing. An empty report is never enough to validate connectivity.
proc fanout_check {label expected} {
  global outdir
  set file $outdir/report.$label
  set n 0
  foreach c {ss tt ff} {
    report_check_types -corner $c -max_fanout -violators -digits 6 > $file.$c
    set fd [open $file.$c]
    set content [read $fd]
    close $fd
    set fd [open $file a]
    puts -nonewline $fd $content
    close $fd
    set seen {}
    foreach line [split $content "\n"] {
      if {[string first "(VIOLATED)" $line] == -1} { continue }
      if {![regexp {^(\S+)\s+8\s+(\d+)\s} $line -> pin count] ||
          ![dict exists $expected $pin] || [dict exists $seen $pin] ||
          [lindex [dict get $expected $pin] 1] != $count} {
        error "Unexpected $c fanout row: $line"
      }
      dict set seen $pin 1
      incr n
    }
    if {[dict size $seen] != [dict size $expected]} { error "Incomplete $label $c report" }
  }
  puts "ECO_FANOUT_ROWS_[string toupper $label] $n"
}

proc net_of {pin} {
  global block
  set it [[$block findInst [file dirname $pin]] findITerm [file tail $pin]]
  if {[$it getIoType] ne "OUTPUT"} { error "$pin is not an output" }
  set net [$it getNet]
  if {[$net getSigType] ne "SIGNAL" || [llength [$net getBTerms]]} { error "Unsafe net at $pin" }
  return $net
}

proc inputs {pin} {
  set result {}
  foreach it [[net_of $pin] getITerms] {
    set name [[$it getInst] getName]/[[$it getMTerm] getName]
    if {$name eq $pin} { continue }
    if {[$it getIoType] ne "INPUT"} { error "Unexpected pin $name" }
    lappend result $name
  }
  return [lsort $result]
}

# Find the nearest legal site across all rows. The previous search could
# move a cell far along x before trying the next row. Use bounding-box
# coordinates, including on flipped rows, and leave two sites each side.
set core [$block getCoreArea]
set grid {}
set occupied {}
foreach row [$block getRows] {
  lassign [$row getOrigin] x y
  set site [$row getSite]
  set sw [$site getWidth]
  set sh [$site getHeight]
  if {$sw != 480 || $sh != 3780 || $x != [$core xMin] ||
      [$row getSiteCount]*$sw + $x != [$core xMax] || [dict exists $grid $y]} {
    error "Unexpected row at $x $y"
  }
  dict set grid $y [$row getOrient]
  dict set occupied $y {}
}
puts "ECO_GRID site=$sw x $sh rows=[dict size $grid]"
set before {}
foreach inst [$block getInsts] {
  dict set before [$inst getName] 1
  set box [$inst getBBox]
  for {set y [$box yMin]} {$y < [$box yMax]} {incr y $sh} {
    if {![dict exists $grid $y]} { error "Off-grid input [$inst getName]" }
    dict lappend occupied $y [list [$box xMin] [$box xMax]]
  }
}
set x0 [$core xMin]
set x1 [$core xMax]
set pad [expr {2*$sw}]
dict for {y intervals} $occupied {
  dict set occupied $y [lsort -integer -index 0 $intervals]
}
proc place_near {name tx ty} {
  global block grid sw sh occupied x0 x1 pad
  set inst [$block findInst $name]
  set w [[$inst getMaster] getWidth]
  if {[[$inst getMaster] getHeight] != $sh} { error "Unexpected height $name" }
  set aim [expr {$x0 + $sw*round(($tx-$w/2-$x0)/double($sw))}]
  set best Inf
  dict for {y orient} $grid {
    set dy [expr {abs($y+$sh/2-$ty)}]
    if {$dy >= $best} { continue }
    set lo $x0
    foreach iv [concat [dict get $occupied $y] [list [list [expr {$x1+$pad}] $x1]]] {
      lassign $iv left right
      set hi [expr {$left-$pad-$w}]
      if {$hi >= $lo} {
        set x [expr {max($lo,min($hi,$aim))}]
        set d [expr {$dy+abs($x+$w/2-$tx)}]
        if {$d < $best} { set best $d; set bx $x; set by $y }
      }
      set lo [expr {max($lo,$right+$pad)}]
    }
  }
  if {$best > 44000} { error "No close site for $name (L1 offset $best DBU)" }
  $inst setOrient [dict get $grid $by]
  $inst setLocation $bx $by
  $inst setPlacementStatus PLACED
  set bb [$inst getBBox]
  if {[$bb xMin] != $bx || [$bb yMin] != $by || ($bx-$x0)%$sw ||
      [$bb xMax] != $bx+$w || [$bb yMax] != $by+$sh} { error "Placement mismatch $name" }
  dict lappend occupied $by [list $bx [expr {$bx+$w}]]
  dict set occupied $by [lsort -integer -index 0 [dict get $occupied $by]]
  puts "ECO_PLACE $name lower_left=$bx,$by orient=[$inst getOrient] target=$tx,$ty offset_L1=$best"
  return $best
}

if {[dict size $plan] != 17} { error "Expected 17 g6 drivers" }
fanout_check before $plan
set newnames {}
set branches {}
set split 0
set worst 0
dict for {pin spec} $plan {
  lassign $spec name count tx ty moving
  set old [inputs $pin]
  set moved [llength $moving]
  if {[[net_of $pin] getName] ne $name || [llength $old] != $count ||
      $moved > 7 || $count-$moved+1 > 7 || $moved != [llength [lsort -unique $moving]]} {
    error "Invalid cut $pin"
  }
  set stay {}
  set load_pins {}
  foreach p $old {
    if {$p in $moving} {
      lappend load_pins [get_pins $p]
    } else {
      lappend stay $p
    }
  }
  if {[llength $load_pins] != $moved} { error "Missing sink $pin" }
  incr split
  set net [get_nets -of_objects [get_pins $pin]]
  puts "ECO_SPLIT $name driver=$pin loads=$count move=$moved target=$tx,$ty"
  insert_buffer -net $net -load_pins $load_pins -buffer_cell sg13cmos5l_buf_2 \
    -buffer_name g7_buf_$split -net_name g7_net_$split
  # OpenROAD uniquifies the requested name. Identify the buffer by the
  # one new input on the original driver and audit both exact pin sets.
  set added {}
  foreach p [inputs $pin] { if {$p ni $old} { lappend added $p } }
  if {[llength $added] != 1 || [file tail $added] ne "A"} { error "Bad new input $pin: $added" }
  set buf [file dirname $added]
  if {[dict exists $before $buf] || [dict exists $newnames $buf] ||
      [[[$block findInst $buf] getMaster] getName] ne "sg13cmos5l_buf_2"} { error "Bad buffer $buf" }
  dict set newnames $buf 1
  dict set branches $pin [lsort [linsert $stay end $buf/A]]
  dict set branches $buf/X [lsort $moving]
  set d [place_near $buf $tx $ty]
  set worst [expr {max($worst,$d)}]
  puts "ECO_SPLIT_NEW $name -> $buf child=[[net_of $buf/X] getName]"
}
puts "ECO_APPLIED split=$split failed=0"
set nnew [expr {[llength [$block getInsts]]-[dict size $before]}]
puts "ECO_NEW_INSTANCES $nnew"
if {$nnew != 17 || [dict size $newnames] != 17 || [dict size $branches] != 34} {
  error "Instance or branch count changed"
}
puts "ECO_PLACE_SUMMARY moved=$nnew unmoved=0 travel_over_44um=0 worst_L1_dbu=$worst"
dict for {pin expect} $branches {
  set seen [inputs $pin]
  if {$seen ne $expect || [llength $seen] > 7} { error "Connectivity mismatch at $pin: $seen" }
  puts "ECO_BRANCH $pin count=[llength $seen] loads=$seen"
}
set newpairs [audit after-place $newnames]
puts "ECO_NEW_OVERLAPS $newpairs"
if {$newpairs} { error "New overlaps" }
check_placement -verbose
fanout_check after {}
set wires 0
foreach net [$block getNets] {
  if {[$net getSigType] in {SIGNAL CLOCK} && [$net getWire] ne "NULL"} { incr wires }
}
puts "ECO_ROUTED_NETS $wires"
if {$wires} { error "Old routed nets remain" }
report_design_area

# Save only the clean input for LibreLane. The independent global route
# below is a screen. Do not use this state unless the log reaches ECO_DONE.
write_db $outdir/tt_um_chimaera.eco.odb
write_sdc $outdir/tt_um_chimaera.eco.sdc
puts ECO_GLOBAL_ROUTE
global_route
estimate_parasitics -global_routing
foreach c {ss tt ff} {
  report_check_types -corner $c -max_slew -max_capacitance -max_fanout \
    -violators -digits 6 >> $outdir/report.estimate
}
puts "ECO_ESTIMATE_BYTES [file size $outdir/report.estimate]"
puts ECO_DONE
