set root /home/aarushlenka/GitRepos/Chimaera
set prep $root/runs/cmos5l-load-isolation-v3-20261017/prepared
set_thread_count 12
read_db $prep/unlegalized.odb
set_placement_padding -global -left 0 -right 0
detailed_placement -max_displacement {30 20}
check_placement -verbose
write_db $prep/legalized-locked.odb
