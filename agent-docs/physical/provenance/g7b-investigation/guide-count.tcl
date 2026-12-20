read_db $::env(ODB)
set block [ord::get_db_block]
set n 0
set covered 0
set wired 0
set guides 0
foreach net [$block getNets] {
  if {[$net getSigType] ni {SIGNAL CLOCK} || [$net getTermCount] < 2} continue
  incr n
  set gc [llength [$net getGuides]]
  if {$gc} { incr covered; incr guides $gc }
  if {[$net getWire] ne "NULL"} { incr wired }
}
puts "GUIDES $::env(ODB) eligible=$n covered=$covered segments=$guides wired=$wired"
