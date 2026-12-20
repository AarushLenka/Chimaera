# Read one snapshot per OpenROAD process. Only stdout is written.
# Collect both sides of every attempt 6 split as well as every g6 offender.
set runs /work/scoping/8x4/runs
set pins {}
set log [open $runs/eco-pre-route6.log r]
while {[gets $log line] >= 0} {
  if {[regexp {^ECO_SPLIT \S+ driver=(\S+)} $line -> pin]} { lappend pins $pin }
  if {[regexp {^ECO_SPLIT_NEW \S+ -> (\S+)} $line -> buf]} { lappend pins $buf/X }
}
close $log
set log [open $runs/g6-fanout-classify.log r]
while {[gets $log line] >= 0} {
  if {[regexp {^FANOUT row pin=(\S+)} $line -> pin]} { lappend pins $pin }
}
close $log
set pins [lsort -unique $pins]
if {[llength $pins] != 71} { error "Unexpected g6 driver set" }

read_db $::env(TRACE_ODB)
set block [ord::get_db_block]
puts "SNAPSHOT $::env(TRACE_ODB) [$block getDbUnitsPerMicron]"
proc describe {iterm} {
  set inst [$iterm getInst]
  set box [$inst getBBox]
  return [list [$inst getName]/[[$iterm getMTerm] getName] [[$inst getMaster] getName] \
    [expr {([$box xMin]+[$box xMax])/2}] [expr {([$box yMin]+[$box yMax])/2}]]
}
foreach pin $pins {
  set inst [$block findInst [file dirname $pin]]
  if {$inst eq "NULL"} { puts "ABSENT $pin"; continue }
  set it [$inst findITerm [file tail $pin]]
  set net [$it getNet]
  if {[$it getIoType] ne "OUTPUT" || [llength [$net getBTerms]]} { error "Check $pin direction/ports" }
  puts "DRIVER [describe $it] [$net getName] [$net getSigType]"
  foreach term [$net getITerms] {
    if {[lindex [describe $term] 0] eq $pin} { continue }
    if {[$term getIoType] ne "INPUT"} { error "Unexpected terminal [describe $term]" }
    puts "SINK $pin [describe $term]"
  }
}
puts TRACE_DONE
