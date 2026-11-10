"""Run xv6's own full usertests suite against the current kernel and report the result.
    python3 harness/run_usertests.py <cpus> [timeout_seconds] [args to usertests, e.g. -q]
Exit code 0 only if usertests prints 'ALL TESTS PASSED'."""
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from xv6run import Xv6

cpus = int(sys.argv[1])
timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 3000
extra = " ".join(sys.argv[3:])
t0 = time.time()
with Xv6(cpus=cpus) as x:
    out = x.run(("usertests " + extra).strip(), timeout=timeout)
tail = "\n".join(out.splitlines()[-25:])
print(tail)
print(f"--- usertests cpus={cpus} wall={time.time() - t0:.0f}s")
sys.exit(0 if "ALL TESTS PASSED" in out else 1)
