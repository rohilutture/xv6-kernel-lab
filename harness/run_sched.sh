#!/usr/bin/env bash
# Fairness measurement: stride vs round robin on one CPU.   bash harness/run_sched.sh [duration_ticks]
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DUR="${1:-300}"
for pol in 1 0; do
  echo "===== policy $pol (1 = stride, 0 = round robin), $DUR ticks ====="
  bash "$HERE/harness/run_one.sh" 1 "schedtest $pol $DUR" 120
done
