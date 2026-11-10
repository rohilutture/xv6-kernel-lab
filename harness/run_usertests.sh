#!/usr/bin/env bash
# Full upstream usertests on 1 and 3 CPUs against the current kernel. Slow (minutes).  bash harness/run_usertests.sh
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
(cd "$HERE/xv6-riscv" && make fs.img kernel/kernel 2>&1 | grep -E "error:|warning:|undefined")
mkdir -p "$HERE/results"
rc=0
for cpus in 3 1; do
  echo "===== usertests, CPUS=$cpus ====="
  timeout 3400 python3 "$HERE/harness/run_usertests.py" $cpus 3200 | tee "$HERE/results/usertests_cpus$cpus.txt"
  [ "${PIPESTATUS[0]}" -ne 0 ] && rc=1
done
echo "usertests overall exit: $rc"
exit $rc
