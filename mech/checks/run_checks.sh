#!/bin/bash
# Enclosure fit check: ./run_checks.sh [board.step]   (about half a minute; needs freecadcmd and python3 with numpy)
export MECH="$(cd "$(dirname "$0")/.." && pwd)" OUT="$(mktemp -d)" N=16
export BOARD="${1:-$MECH/../boards/quad_power_profiler/quad_power_profiler.step}"
for K in $(seq 0 15); do K=$K timeout 100 freecadcmd "$MECH/checks/fit.py" >/dev/null 2>&1 & done; wait
{ python3 "$MECH/checks/summary.py"
  for c in 0.1 0.2; do timeout 100 python3 "$MECH/checks/insertion.py" $c > "$OUT/i$c" & done; wait; cat "$OUT"/i*; } | tee "$MECH/checks/fit_result.txt"
