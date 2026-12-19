# Copyright 2020-2022 Efabless Corporation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
proc drt_run {i args} {
    set directory "drt-run-${i}"
    file mkdir "$::env(STEP_DIR)/$directory"
    set output_drc "-output_drc $::env(STEP_DIR)/$directory/$::env(DESIGN_NAME).drc"
    antenna_loads::apply_splits $i "$::env(STEP_DIR)/$directory"
    log_cmd detailed_route {*}$args {*}$output_drc
    if { $::env(DRT_SAVE_SNAPSHOTS) } {
        foreach snapshot [glob -nocomplain $::env(STEP_DIR)/drt_iter*.odb] {
            file rename -force $snapshot $::env(STEP_DIR)/$directory/[file tail $snapshot]
        }
    }
    foreach drc_file [glob -nocomplain $::env(STEP_DIR)/$directory/*.drc] {
        file copy -force $drc_file $::env(STEP_DIR)/[file tail $drc_file]
    }
    write_db $::env(STEP_DIR)/$directory/$::env(DESIGN_NAME).odb
}

source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
read_current_odb

# Create NDRs
if { [info exists ::env(NON_DEFAULT_RULES)] } {
    dict for {ndr_name values} $::env(NON_DEFAULT_RULES) {
        puts "Creating NDR for $ndr_name:"
        dict with values {
            puts "  width: $width"
            puts "  spacing: $spacing"
            puts "  via: $via"

            if {$via eq "None"} {
                create_ndr -name $ndr_name \
                    -width $width \
                    -spacing $spacing
            } else {
                create_ndr -name $ndr_name \
                    -width $width \
                    -spacing $spacing \
                    -via $via
            }
        }
    }
}

# Assign NDRs to nets
if { [info exists ::env(DRT_ASSIGN_NDR)] } {
    dict for {net_regex ndr_name} $::env(DRT_ASSIGN_NDR) {
        puts "\[INFO\] Assigning NDR '$ndr_name' to nets matching '$net_regex'"
        if { $net_regex != {^$} } {
            set odb_nets [$::block getNets]
            foreach net $odb_nets {
                set net_name [odb::dbNet_getName $net]
                if { [regexp "$net_regex" $net_name full] } {
                    puts "\[INFO\] Net '$net_name' matched '$net_regex', assigning NDR '$ndr_name'…"
                    assign_ndr -ndr $ndr_name -net $net_name
                }
            }
        }
    }
}

# Disable auto-taper on selected nets (keep full NDR width all the way to the pins)
if { [info exists ::env(DRT_DISABLE_AUTO_TAPER)] } {
    foreach net_regex $::env(DRT_DISABLE_AUTO_TAPER) {
        puts "\[INFO\] Disabling detailed-routing auto-taper on nets matching '$net_regex'"
        if { $net_regex != {^$} } {
            set odb_nets [$::block getNets]
            foreach net $odb_nets {
                set net_name [odb::dbNet_getName $net]
                if { [regexp "$net_regex" $net_name full] } {
                    puts "\[INFO\] Net '$net_name' matched '$net_regex', disabling auto-taper…"
                    set_routing_auto_taper -net $net_name -disable
                }
            }
        }
    }
}

set drc_report_iter_step_arg ""
if { $::env(DRT_SAVE_SNAPSHOTS) } {
    set_debug_level DRT snapshot 1
    set drc_report_iter_step_arg "-drc_report_iter_step 1"
    detailed_route_debug -snapshot_dir "$::env(STEP_DIR)"
}
if { [info exists ::env(DRT_SAVE_DRC_REPORT_ITERS)] } {
    set drc_report_iter_step_arg "-drc_report_iter_step $::env(DRT_SAVE_DRC_REPORT_ITERS)"
}

# Chimaera 8x4 additions for incremental guide updates
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
# Physical ECO for signal nets driven over eight by antenna repair.
# Run immediately before each ordinary detailed_route pass. The site search
# is the one from eco-pre-route7, isolated from LibreLane's global variables.
namespace eval antenna_loads {
proc net_of {pin} {
  variable block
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
proc index_sites {} {
  variable block; variable grid; variable sw; variable sh
  variable occupied; variable x0; variable x1; variable pad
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
  foreach inst [$block getInsts] {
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
}
proc place_near {name tx ty} {
  variable block; variable grid; variable sw; variable sh
  variable occupied; variable x0; variable x1; variable pad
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


}

namespace eval antenna_loads {
proc reports {path} {
  set all {}
  foreach c $::env(PNR_CORNERS) {
    report_check_types -corner $c -max_fanout -violators -digits 6 > $path.$c.rpt
    set fh [open $path.$c.rpt r]
    set rows {}
    while {[gets $fh line] >= 0} {
      if {![string match "*(VIOLATED)*" $line]} { continue }
      if {![regexp {^(\S+)\s+8\s+(\d+)\s} $line -> pin n]} { error "Unknown fanout row $line" }
      lappend rows [list $pin $n]
    }
    close $fh
    lappend all [lsort $rows]
  }
  if {[llength $all] != 3 || [llength [lsort -unique $all]] != 1} { error "Corners disagree: $all" }
  return [lindex $all 0]
}

proc xy {p} {
  variable block
  set box [[$block findInst [file dirname $p]] getBBox]
  return [list [expr {([$box xMin]+[$box xMax])/2}] [expr {([$box yMin]+[$box yMax])/2}]]
}
proc distance {a b} {
  lassign $a x y
  lassign $b s t
  return [expr {abs($x-$s)+abs($y-$t)}]
}
proc span {pts} {
  set x [lsort -integer -index 0 $pts]
  set y [lsort -integer -index 1 $pts]
  return [expr {[lindex $x end 0]-[lindex $x 0 0]+[lindex $y end 1]-[lindex $y 0 1]}]
}

# Keep diodes with their nearest functional load. Try cuts along both axes
# from both ends. Prefer short balanced branches with spare input capacity.
proc partition {pin old} {
  variable block
  set groups {}
  set diodes {}
  foreach p $old {
    set cell [[[$block findInst [file dirname $p]] getMaster] getName]
    if {$cell eq "sg13cmos5l_antennanp"} {
      lappend diodes $p
    } else {
      dict set groups $p [list $p]
    }
  }
  if {![llength $diodes] || [dict size $groups] < 2} { error "Unsupported target $pin" }
  foreach d $diodes {
    set best Inf
    foreach p [dict keys $groups] {
      set dist [distance [xy $d] [xy $p]]
      if {$dist < $best} { set best $dist; set nearest $p }
    }
    dict lappend groups $nearest $d
  }
  set points {}
  foreach p [dict keys $groups] { lappend points [list {*}[xy $p] $p] }
  set best Inf
  lassign [xy $pin] dx dy
  foreach axis {0 1} {
    foreach direction {-increasing -decreasing} {
      set move {}
      foreach item [lsort -integer -index $axis $direction $points] {
        lappend move {*}[dict get $groups [lindex $item 2]]
        set b [llength $move]
        set a [expr {[llength $old]+1-$b}]
        if {$a > 8 || $b > 8 || $a < 2} { continue }
        set parent [list [list $dx $dy]]
        set child {}
        set sx 0
        set sy 0
        foreach p $old {
          set pos [xy $p]
          if {$p in $move} {
            lappend child $pos
            incr sx [lindex $pos 0]
            incr sy [lindex $pos 1]
          } else { lappend parent $pos }
        }
        foreach k {1 2 3 4} {
          set tx [expr {$dx+($sx/$b-$dx)*$k/4}]
          set ty [expr {$dy+($sy/$b-$dy)*$k/4}]
          set pspan [span [linsert $parent end [list $tx $ty]]]
          set cspan [span [linsert $child end [list $tx $ty]]]
          set cost [expr {$pspan+$cspan+max($pspan,$cspan)+30000*abs($a-$b)+
                          (max($a,$b)==8 ? 1000000 : 0)}]
          if {$cost < $best} {
            set best $cost
            set result [list $tx $ty $move]
          }
        }
      }
    }
  }
  if {$best eq "Inf"} { error "No partition keeping diode groups intact: $pin" }
  return $result
}
}

proc antenna_loads::apply_splits {pass dir} {
  variable block
  set block [ord::get_db_block]
  if {$::env(CLOCK_PERIOD) != 20 || $::env(DESIGN_NAME) ne "tt_um_chimaera" ||
      $::env(GRT_ALLOW_CONGESTION) || [[$block getDieArea] xMax] != 1724160 ||
      [[$block getDieArea] yMax] != 710640} { error "Unexpected design or routing settings" }
  set targets [reports $dir/before]
  puts "ANT_ECO_BEGIN pass=$pass rows=[llength $targets]"
  if {![llength $targets]} { return }
  index_sites
  set n0 [llength [$block getInsts]]
  set count 0
  set branches {}
  set bufs {}
  global_route -start_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS)
  foreach row $targets {
    lassign $row pin n
    set net [net_of $pin]
    set old [inputs $pin]
    if {[llength $old] != $n || $n <= 8} { error "Input count mismatch on $pin" }
    lassign [partition $pin $old] tx ty move
    set loads {}
    set stay {}
    foreach p $old {
      if {$p in $move} {
        set obj [get_pins $p]
        if {[llength $obj] != 1} { error "Missing/ambiguous pin $p" }
        lappend loads $obj
      } else { lappend stay $p }
    }
    # Only the parent wire becomes invalid when its terminal set changes.
    if {[$net getWire] ne "NULL"} { odb::dbWire_destroy [$net getWire] }
    incr count
    set name [$net getName]
    puts "ANT_ECO_SPLIT pass=$pass driver=$pin net=$name inputs=$n move=$move"
    set suffix [format "%d_%d_" $pass $count]
    insert_buffer -net [get_nets -of_objects [get_pins $pin]] -load_pins $loads \
      -buffer_cell sg13cmos5l_buf_2 -buffer_name antbuf_$suffix -net_name antnet_$suffix
    set added {}
    foreach p [inputs $pin] { if {$p ni $old} { lappend added $p } }
    if {[llength $added] != 1 || [file tail $added] ne "A"} { error "Wrong split on $pin" }
    set buf [file dirname $added]
    if {![string match "antbuf_$suffix*" $buf]} { error "Unknown buffer $buf" }
    lappend bufs $buf
    place_near $buf $tx $ty
    dict set branches $pin [lsort [linsert $stay end $buf/A]]
    dict set branches $buf/X [lsort $move]
    puts "ANT_ECO_NEW parent=$name buf=$buf child=[[net_of $buf/X] getName]"
  }
  global_connect
  foreach name $bufs {
    set inst [$block findInst $name]
    foreach {mterm supply} {VDD VPWR VSS VGND} {
      if {[[[$inst findITerm $mterm] getNet] getName] ne $supply} { error "Power unconnected $name" }
    }
  }
  check_placement -verbose
  global_route -end_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose
  if {[llength [$block getInsts]] != $n0+$count || [dict size $branches] != 2*$count} {
    error "Unexpected number of new cells or branches"
  }
  dict for {pin intended} $branches {
    set actual [inputs $pin]
    set guides [llength [[net_of $pin] getGuides]]
    if {$actual ne $intended || [llength $actual] > 8 || $guides == 0} {
      error "Connectivity or routing guide mismatch for $pin: $actual guides=$guides"
    }
    puts "ANT_ECO_BRANCH $pin count=[llength $actual] guides=$guides loads=$actual"
  }
  if {[llength [reports $dir/after]]} { error "Fanout still over eight" }
  puts "ANT_ECO_DONE pass=$pass splits=$count"
}

set i 0

set drt_args [list]
lappend drt_args -droute_end_iter $::env(DRT_OPT_ITERS)
lappend drt_args -or_seed 42
lappend drt_args -verbose 1
lappend drt_args {*}$drc_report_iter_step_arg
drt_run $i {*}$drt_args

incr i

if { ![info exists ::env(DIODE_CELL)] } {
    puts "\[INFO\] Skipping post-DRT antenna repair: 'DIODE_CELL' not set."
} elseif { $::env(DRT_ANTENNA_REPAIR_ITERS) == 0 } {
    puts "\[INFO\] Skipping post-DRT antenna repair: DRT_ANTENNA_REPAIR_ITERS set to 0."
} else {
    set diode_cell [lindex [split $::env(DIODE_CELL) "/"] 0]

    set arg_list [list]
    lappend arg_list $diode_cell
    lappend arg_list -ratio_margin $::env(GRT_ANTENNA_REPAIR_MARGIN)
    append_if_flag arg_list GRT_ALLOW_CONGESTION -allow_congestion
    append_if_flag arg_list DRT_ANTENNA_REPAIR_JUMPER_ONLY -jumper_only
    append_if_flag arg_list DRT_ANTENNA_REPAIR_DIODE_ONLY -diode_only

    while {$i <= $::env(DRT_ANTENNA_REPAIR_ITERS) && [log_cmd check_antennas]} {
        puts "\[INFO\] Running antenna repair iteration $i…"
        set diodes_inserted [log_cmd repair_antennas {*}$arg_list]
        
        if {$diodes_inserted || $::env(DRT_ANTENNA_REPAIR_JUMPER_ONLY)} {
            drt_run $i {*}$drt_args
        } else {
            puts "\[INFO\] No diodes inserted. Ending antenna repair iterations."
            break
        }
        incr i
    }
}
write_views
