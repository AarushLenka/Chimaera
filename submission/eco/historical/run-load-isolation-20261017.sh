#!/usr/bin/env bash
set -euo pipefail
cd /home/aarushlenka/GitRepos/Chimaera
trial_tag="${1:-cmos5l-load-isolation-decap-slots-20261017}"
case "$trial_tag" in
  cmos5l-load-isolation-decap-slots-20261017|cmos5l-load-isolation-neighbours-20261017|cmos5l-load-isolation-signal-reroute-20261017) ;;
  *) exit 2 ;;
esac
export PATH="$PWD/.local-cmos5l/venv311/bin:$PATH"
export PDK_ROOT="$PWD/.local-cmos5l/pdk"
export MPLCONFIGDIR="$PWD/.local-cmos5l/mpl"
set +e
rtk proxy python -u -m librelane \
  --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized \
  --pdk-root "$PDK_ROOT" --pdk ihp-sg13cmos5l --manual-pdk \
  --design-dir "$PWD/src" \
  --with-initial-state "runs/$trial_tag/prepared/state_in.json" \
  --from OpenROAD.GlobalRouting \
  --skip OpenROAD.ResizerTimingPostGRT \
  --run-tag "$trial_tag" --force-run-dir "runs/$trial_tag" \
  ".local-cmos5l/$trial_tag.json"
flow_exit=$?
rtk proxy python .local-cmos5l/run-isolated-precheck-20261017.py "$trial_tag"
precheck_exit=$?
rtk proxy python .local-cmos5l/finish-load-isolation-20261017.py "$flow_exit" "$precheck_exit" "$trial_tag"
exit "$flow_exit"
