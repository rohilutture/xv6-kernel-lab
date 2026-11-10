#!/usr/bin/env bash
# Run upstream usertests on the UNMODIFIED base commit, to compare its console noise against the modified kernel.
#   bash scripts/baseline_usertests.sh
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE=/root/xv6-base
rm -rf "$BASE" && mkdir -p "$BASE"
git -C "$HERE/xv6-riscv" archive "$(cat "$HERE/BASE_COMMIT")" | tar -x -C "$BASE"
mkdir -p "$HERE/results"
XV6_DIR="$BASE" timeout 1500 python3 "$HERE/harness/run_usertests.py" 3 1200 | tee "$HERE/results/usertests_baseline_cpus3.txt"
