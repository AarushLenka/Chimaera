#!/usr/bin/env bash
set -euo pipefail
cd /home/aarushlenka/GitRepos/Chimaera
export PATH="$PWD/.local-cmos5l/venv311/bin:$PATH"
export PDK_ROOT="$PWD/.local-cmos5l/pdk"
export MPLCONFIGDIR="$PWD/.local-cmos5l/mpl"
python tt/tt_tool.py --create-user-config --ihp
mkdir -p runs/cmos5l-restart-20261014
set +e
python -u -m librelane \
  --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized \
  --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk \
  --with-initial-state src/runs/m3-capacity/06-openroad-stamidpnr-3/state_out.json \
  --from OpenROAD.DetailedRouting \
  --run-tag cmos5l-restart-20261014 \
  --force-run-dir runs/cmos5l-restart-20261014 \
  src/config_merged.json
run_exit=$?
printf '%s\n' "$run_exit" > .local-cmos5l/restart.exit
exit "$run_exit"
