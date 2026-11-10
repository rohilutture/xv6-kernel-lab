"""Run one command inside xv6 and print its output.   python3 harness/run_one.py <cpus> "<command>" [timeout]"""
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from xv6run import Xv6

cpus, cmd = int(sys.argv[1]), sys.argv[2]
timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 300
t0 = time.time()
with Xv6(cpus=cpus) as x:
    out = x.run(cmd, timeout=timeout)
print(out)
print(f"--- {time.time() - t0:.1f}s wall, cpus={cpus}")
