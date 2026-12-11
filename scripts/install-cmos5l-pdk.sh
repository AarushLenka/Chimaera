#!/usr/bin/env bash
set -euo pipefail

# Exact PDK revision used by TinyTapeout/tt-gds-action@ihp-cmos5l.
pdk_root="${PDK_ROOT:-}"
pdk_repo="https://github.com/IHP-GmbH/IHP-Open-PDK.git"
pdk_revision="2bbec755dc67ca3db0261c3d6163e15735d66710"

if [[ -z "$pdk_root" ]]; then
  echo "Set PDK_ROOT to a fresh directory before running this script." >&2
  exit 2
fi
if [[ -e "$pdk_root" ]] && [[ -n "$(find "$pdk_root" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
  echo "Refusing to overwrite a non-empty PDK_ROOT: $pdk_root" >&2
  exit 2
fi

mkdir -p "$pdk_root"
git -C "$pdk_root" init -q
git -C "$pdk_root" fetch -q --depth 1 "$pdk_repo" "$pdk_revision"
git -C "$pdk_root" checkout -q FETCH_HEAD
echo "IHP-Open-PDK $pdk_revision" > "$pdk_root/ihp-sg13cmos5l/SOURCES"
printf 'Installed ihp-sg13cmos5l at %s\n' "$pdk_revision"
