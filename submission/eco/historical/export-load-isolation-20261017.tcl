set root /home/aarushlenka/GitRepos/Chimaera
set tag cmos5l-load-isolation-decap-slots-20261017
if {[info exists ::env(CHIMAERA_ECO_TAG)]} {set tag $::env(CHIMAERA_ECO_TAG)}
set prep $root/runs/$tag/prepared
read_liberty $root/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_typ_1p20V_25C.lib
read_db $prep/tt_um_chimaera.odb
write_verilog $prep/tt_um_chimaera.nl.v
write_verilog -include_pwr_gnd $prep/tt_um_chimaera.pnl.v
check_placement -verbose
set marker [open $prep/PLACEMENT-PASS.txt w]
puts $marker "check_placement -verbose passed on verified prepared ODB"
close $marker
