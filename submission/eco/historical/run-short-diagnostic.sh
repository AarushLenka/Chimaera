#!/usr/bin/env bash
set -euo pipefail
cd /home/aarushlenka/GitRepos/Chimaera
export PATH="$PWD/.local-cmos5l/venv311/bin:$PATH"
export PDK_ROOT="$PWD/.local-cmos5l/pdk"
export MPLCONFIGDIR="$PWD/.local-cmos5l/mpl"
set +e
rtk proxy python -u -m librelane \
  --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized \
  --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk \
  --design-dir "$PWD/src" \
  --with-initial-state src/runs/m3-capacity/06-openroad-stamidpnr-3/state_out.json \
  --from OpenROAD.DetailedRouting \
  --run-tag cmos5l-shorts-diagnostic-20261015 \
  --force-run-dir runs/cmos5l-shorts-diagnostic-20261015 \
  .local-cmos5l/shorts-diagnostic-20261015.json
run_exit=$?
printf '%s\n' "$run_exit" > .local-cmos5l/shorts-diagnostic-20261015.exit
rtk proxy date -Is > .local-cmos5l/shorts-diagnostic-20261015.finished-at
exit "$run_exit"
