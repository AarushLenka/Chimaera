#!/usr/bin/env bash
# Finish the g6 packaging after the exact-GDS precheck ends.
# Order: wait for precheck -> build candidate -> verify -> audit -> swap
# submission/ -> re-verify. Stops at the first failure and never swaps
# submission/ unless every check passed.
set -euo pipefail
ROOT=/home/aarushlenka/GitRepos/Chimaera
cd "$ROOT"
LOG=scoping/8x4/runs/g6-finish.log
exec >>"$LOG" 2>&1
echo "finish start $(date -Is)"

PROV=scoping/8x4/runs/g6-precheck/PROVENANCE.json
for _ in $(seq 1 1440); do
  if [ -f "$PROV" ] && grep -q '"exit_code"' "$PROV"; then break; fi
  sleep 15
done
[ -f "$PROV" ] || { echo "FAIL: no $PROV"; exit 1; }
code=$(python3 -c "import json;print(json.load(open('$PROV'))['exit_code'])")
echo "precheck exit_code=$code"
[ "$code" = "0" ] || { echo "FAIL: precheck exit code $code"; exit 1; }

CAND=scoping/8x4/submission-g6-candidate
if [ -e "$CAND" ]; then echo "FAIL: $CAND already exists"; exit 1; fi
python3 scoping/8x4/checks/build-8x4-package.py \
  scoping/8x4/runs/g6-fanout-split2 scoping/8x4/runs/g6-precheck \
  scoping/8x4/runs/gl-test-g6 "$CAND"
echo "build done"
python3 scripts/verify-custom-gds.py --package "$CAND" --require-ready
python3 scripts/audit-physical-signoff.py scoping/8x4/runs/g6-fanout-split2
echo "candidate verified"

RET=scoping/8x4/submission-g4-eco4-retired
if [ -e "$RET" ]; then echo "FAIL: $RET already exists"; exit 1; fi
mv submission "$RET"
mv "$CAND" submission
python3 scripts/verify-custom-gds.py --require-ready
python3 scripts/audit-physical-signoff.py scoping/8x4/runs/g6-fanout-split2
python3 scripts/verify-submission-route.py
echo "SWAP_DONE $(date -Is)"
echo "GDS_SHA $(sha256sum submission/gds/tt_um_chimaera.gds | cut -d' ' -f1)"
echo "FILES $(python3 -c "import json;print(len(json.load(open('submission/MANIFEST.json'))['files']))")"
