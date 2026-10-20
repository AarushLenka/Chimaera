#!/usr/bin/env bash
set -euo pipefail
cd /home/aarushlenka/GitRepos/Chimaera
trial_tag="${1:-cmos5l-targeted-ripup-20261016}"
case "$trial_tag" in
  cmos5l-targeted-ripup-20261016|cmos5l-postantenna-cover-20261016|cmos5l-single-wire-20261016) ;;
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
  --from OpenROAD.DetailedRouting \
  --run-tag "$trial_tag" \
  --force-run-dir "runs/$trial_tag" \
  ".local-cmos5l/$trial_tag.json"
run_exit=$?
printf '%s\n' "$run_exit" > ".local-cmos5l/$trial_tag.exit"
rtk proxy date -Is > ".local-cmos5l/$trial_tag.finished-at"
exit "$run_exit"
