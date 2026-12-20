# Classify the surviving max-fanout rows of a signoff run (default g6-fanout-split2;
# set FANOUT_RUN to choose another run).
# Read-only: opens the final ODB, reads the slow-corner checks.rpt fanout table,
# and prints one line per row with its master, driver net, ODB signal type and
# sink count. No timing analysis, no repair, no writes.

set run  g6-fanout-split2
if {[info exists ::env(FANOUT_RUN)]} { set run $::env(FANOUT_RUN) }
set odb  /work/scoping/8x4/runs/$run/final/odb/tt_um_chimaera.odb
set rpt  /work/scoping/8x4/runs/$run/18-openroad-stapostpnr/nom_slow_1p08V_125C/checks.rpt

read_db $odb
set block [ord::get_db_block]

# Parse the "max fanout" table: "pin limit fanout (VIOLATED)".
set fh [open $rpt r]
set in_table 0
set rows {}
foreach line [split [read $fh] "\n"] {
  if {[string match "max fanout*" $line]} { set in_table 1; continue }
  if {!$in_table} { continue }
  if {[string match "max slew*" $line] || [string match "max cap*" $line]} { break }
  if {![regexp {^(\S+)\s+(\d+)\s+(\d+)} $line -> pin limit fanout]} { continue }
  lappend rows [list $pin $limit $fanout]
}
close $fh

proc sigtype {pinname} {
  set parts [split $pinname "/"]
  set iterm [lindex $parts end]
  set inst  [join [lrange $parts 0 end-1] "/"]
  set dbinst [[ord::get_db_block] findInst $inst]
  if {$dbinst == "NULL"} { return "NO_INST" }
  set dbiterm [$dbinst findITerm $iterm]
  if {$dbiterm == "NULL"} { return "NO_ITERM" }
  set dbnet [$dbiterm getNet]
  if {$dbnet == "NULL"} { return "NO_NET" }
  return [$dbnet getSigType]
}

set counts [dict create CLOCK 0 SIGNAL 0 POWER 0 GROUND 0 OTHER 0]
set over10 0
foreach row $rows {
  lassign $row pin limit fanout
  set t [sigtype $pin]
  if {[dict exists $counts $t]} {
    dict incr counts $t
  } else {
    dict incr counts OTHER
  }
  if {$fanout > 10} { incr over10 }
  set parts [split $pin "/"]
  set inst [join [lrange $parts 0 end-1] "/"]
  set dbinst [$block findInst $inst]
  set master "UNKNOWN"
  if {$dbinst != "NULL"} { set master [$dbinst getMaster] }
  if {$master ne "UNKNOWN"} { set master [$master getName] }
  puts [format "FANOUT row pin=%-16s master=%-20s type=%-7s limit=%s fanout=%s" \
      $pin $master $t $limit $fanout]
}
puts "FANOUT_TOTAL [llength $rows]"
foreach t {CLOCK SIGNAL POWER GROUND OTHER} {
  puts "FANOUT_TYPE $t [dict get $counts $t]"
}
puts "FANOUT_OVER_SDC10 $over10"
puts "FANOUT_CLASSIFY_DONE"
