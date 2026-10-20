# Exact baseline models, constraints and extraction; no historical RC constants.
set root /home/aarushlenka/GitRepos/Chimaera
set baseline $root/runs/cmos5l-single-wire-20261016
set pdk $root/.local-cmos5l/pdk/ihp-sg13cmos5l
set_thread_count 12
set_cmd_units -time ns -capacitance pF -current mA -voltage V -resistance kOhm -distance um
define_corners nom_fast_1p32V_m40C nom_slow_1p08V_125C nom_typ_1p20V_25C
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
foreach corner {nom_fast_1p32V_m40C nom_slow_1p08V_125C nom_typ_1p20V_25C} {
    read_spef -corner $corner $baseline/final/spef/nom/tt_um_chimaera.nom.spef
}
set_propagated_clock [all_clocks]
