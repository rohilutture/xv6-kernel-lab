"""Boot the stock (or modified) kernel and run a few shell commands. Usage: python3 harness/smoke_baseline.py"""
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from xv6run import Xv6

t0 = time.time()
with Xv6(cpus=1) as x:
    print(f"booted in {time.time() - t0:.1f}s")
    print("boot log tail:", repr(x.boot_log[-120:]))
    print("echo ->", repr(x.run("echo hello xv6")))
    ls = x.run("ls")
    print("ls ->", ls.split()[:12])
    assert "hello xv6" in x.run("echo hello xv6") and "README" in ls, "baseline smoke failed"
print("baseline smoke ok")
