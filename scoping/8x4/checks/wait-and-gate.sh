#!/bin/bash
# Wait for the chimaera-g6 flow container to exit, then run the strict gate.
# Writes scoping/8x4/runs/g6-gate.log and g6-fanout-split2/gate-result.json.
# Never touches submission/.
set -u
cd "$(dirname "$0")/../../.." || exit 1   # repository root
RUN=scoping/8x4/runs/g6-fanout-split2
LOG=scoping/8x4/runs/g6-gate.log
: > "$LOG"
echo "watch start $(date -Is)" >> "$LOG"

while docker ps -q --filter name=chimaera-g6 | grep -q .; do
  sleep 60
done

echo "container gone $(date -Is)" >> "$LOG"
if [ -s "$RUN/error.log" ]; then
  echo "--- error.log ---" >> "$LOG"
  tail -40 "$RUN/error.log" >> "$LOG"
fi

if [ ! -f "$RUN/final/metrics.json" ]; then
  echo "GATE: NO FINAL METRICS (flow failed before final/)" >> "$LOG"
  exit 1
fi

python3 scoping/8x4/checks/gate-run.py "$RUN" scoping/8x4/runs/g4-eco4 >> "$LOG" 2>&1
rc=$?
echo "gate exit $rc" >> "$LOG"
echo "gate exit $rc"
exit $rc
