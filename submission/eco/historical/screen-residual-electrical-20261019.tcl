# Read-only extracted replay and sizing feasibility. Never writes design views.
set root /home/aarushlenka/GitRepos/Chimaera
set baseline $root/runs/cmos5l-load-isolation-grt-to-drt-20261018
set pdk $root/.local-cmos5l/pdk/ihp-sg13cmos5l
set_thread_count 12
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
set corners {nom_fast_1p32V_m40C nom_slow_1p08V_125C nom_typ_1p20V_25C}
define_corners {*}$corners
foreach {corner suffix iosuffix} {
    nom_fast_1p32V_m40C fast_1p32V_m40C fast_1p32V_3p6V_m40C
    nom_slow_1p08V_125C slow_1p08V_125C slow_1p08V_3p0V_125C
    nom_typ_1p20V_25C typ_1p20V_25C typ_1p2V_3p3V_25C
} {
    read_liberty -corner $corner $pdk/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_$suffix.lib
    read_liberty -corner $corner $pdk/libs.ref/sg13cmos5l_io/lib/sg13cmos5l_io_$iosuffix.lib
}
read_db $baseline/final/odb/tt_um_chimaera.odb
read_sdc $baseline/final/sdc/tt_um_chimaera.sdc
foreach corner $corners {
    read_spef -corner $corner $baseline/final/spef/nom/tt_um_chimaera.nom.spef
}
set_propagated_clock [all_clocks]
foreach corner $corners {
    puts "REPLAY $corner setup=[sta::worst_slack -corner $corner -max] hold=[sta::worst_slack -corner $corner -min]"
}
set block [ord::get_db_block]
foreach name {fanout4867 fanout4908 fanout5005 fanout513 _31203_ _42024_ _50131_ _54147_} {
    set inst [$block findInst $name]
    set master [$inst getMaster]
    puts "CELL $name master=[$master getName] origin=[$inst getOrigin] size=[$master getWidth]x[$master getHeight] orient=[$inst getOrient]"
}
foreach name {sg13cmos5l_buf_2 sg13cmos5l_nor2b_2 sg13cmos5l_nor4_2 sg13cmos5l_nand2_2} {
    set master [[ord::get_db] findMaster $name]
    if {$master == "NULL"} {
        puts "MASTER $name unavailable"
    } else {
        puts "MASTER $name size=[$master getWidth]x[$master getHeight]"
    }
}
help resize
help replace_cell
foreach {name master} {
    fanout4867 sg13cmos5l_buf_2
    fanout4908 sg13cmos5l_buf_2
    fanout5005 sg13cmos5l_buf_2
    fanout513 sg13cmos5l_buf_2
    _31203_ sg13cmos5l_nor2b_2
    _42024_ sg13cmos5l_nor4_2
    _50131_ sg13cmos5l_nand2_2
    _54147_ sg13cmos5l_nand2_2
} {
    replace_cell $name $master
    set inst [$block findInst $name]
    set box [$inst getBBox]
    set overlaps {}
    foreach other [$block getInsts] {
        if {$other == $inst} {continue}
        set b [$other getBBox]
        if {[$b xMin] < [$box xMax] && [$b xMax] > [$box xMin] && [$b yMin] < [$box yMax] && [$b yMax] > [$box yMin]} {
            lappend overlaps "[$other getName]:[[$other getMaster] getName]"
        }
    }
    puts "CANDIDATE $name master=[[$inst getMaster] getName] overlaps=$overlaps"
}
puts "SCREEN_ONLY: old extracted wires retained; sizing effects are provisional, not routed signoff."
foreach corner $corners {
    puts "SCREEN $corner setup=[sta::worst_slack -corner $corner -max] hold=[sta::worst_slack -corner $corner -min]"
    report_check_types -corner $corner -max_slew -max_capacitance -violators -digits 6
}
puts "RESIDUAL_REPLAY_COMPLETE"
