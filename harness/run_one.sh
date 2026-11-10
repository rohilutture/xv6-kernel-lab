#!/usr/bin/env bash
# Rebuild (kernel + user programs + fs.img) and run one command in xv6.   bash harness/run_one.sh <cpus> "<cmd>" [timeout]
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
(cd "$HERE/xv6-riscv" && make fs.img kernel/kernel 2>&1 | grep -E "error:|warning:|undefined" )
cd "$HERE" && timeout "${3:-400}" python3 harness/run_one.py "$1" "$2" "${3:-300}"
