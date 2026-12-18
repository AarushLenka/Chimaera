set runs /work/scoping/8x4/runs
set lib /work/.local-cmos5l/pdk/ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib
source $runs/g7-fanout-split3/07-openroad-detailedrouting/_env.tcl
set ::env(STEP_DIR) /screen
set ::env(SCRIPTS_DIR) /nix/store/6a08ghhhzl5a07nr0ly762yh1ah6m5bj-python3-3.13.13-env/lib/python3.13/site-packages/librelane/scripts
define_corners {*}$::env(PNR_CORNERS)
foreach c $::env(PNR_CORNERS) {
  read_liberty -corner $c $lib/sg13cmos5l_stdcell_[string range $c 4 end].lib
}
set mode $::env(PROBE)
if {$mode eq "grt"} {
  read_db $::env(CURRENT_ODB)
} else {
  read_db $runs/g6-fanout-split2/07-openroad-detailedrouting/drt-run-0/tt_um_chimaera.odb
}
read_sdc $runs/g7-fanout-split3/05-openroad-resizertimingpostgrt/tt_um_chimaera.sdc
set ::tech [ord::get_db_tech]
source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl
source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl
if {$mode ne "grt"} {
  check_antennas
  repair_antennas sg13cmos5l_antennanp -ratio_margin 10
}
source /work/scoping/8x4/checks/eco-antenna-loads.tcl
antenna_loads::apply_splits 0 /screen
write_db /screen/split.odb
puts SCREEN_DONE
