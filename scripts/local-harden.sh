#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tt_python="${TT_PYTHON:-${LIBRELANE_VENV:-}/bin/python}"
if [[ "$tt_python" == "/bin/python" ]]; then
  tt_python="python3"
fi
tt_dir="${TT_SUPPORT_TOOLS_DIR:-$repo_dir/tt}"
pdk_root="${PDK_ROOT:-}"

# Match Tiny Tapeout's current CMOS5L action: tt-support-tools derives the
# 6x4 die/template from info.yaml and LibreLane runs in Docker.
if ! command -v "$tt_python" >/dev/null 2>&1 && [[ ! -x "$tt_python" ]]; then
  echo "Python for the Tiny Tapeout environment was not found: $tt_python" >&2
  echo "Activate the guide's venv or set TT_PYTHON=/path/to/venv/bin/python." >&2
  exit 2
fi
if [[ "$tt_python" == */* ]]; then
  tt_bin_dir="$(cd "$(dirname "$tt_python")" && pwd)"
else
  tt_bin_dir="$(dirname "$(command -v "$tt_python")")"
fi
export PATH="$tt_bin_dir:$PATH"
if [[ ! -f "$tt_dir/tt_tool.py" ]]; then
  echo "tt-support-tools not found at $tt_dir" >&2
  echo "Clone branch ihp-sg13cmos5l there as described in the local-hardening guide." >&2
  exit 2
fi
if [[ -z "$pdk_root" || ! -d "$pdk_root/ihp-sg13cmos5l" ]]; then
  echo "Fresh IHP SG13C5L PDK not found under PDK_ROOT." >&2
  echo "Run scripts/install-cmos5l-pdk.sh, then export PDK_ROOT." >&2
  exit 2
fi
if ! grep -Fq 'tiles: "6x4"' "$repo_dir/info.yaml"; then
  echo "Refusing to harden: info.yaml is not configured for the fixed 6x4 allocation." >&2
  exit 2
fi

cd "$repo_dir"
export PDK_ROOT="$pdk_root"
"$tt_python" "$tt_dir/tt_tool.py" --create-user-config --ihp
exec "$tt_python" "$tt_dir/tt_tool.py" --harden --ihp
