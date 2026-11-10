"""End-to-end tests of the modified xv6 kernel. Boots QEMU several times and asserts on what the in-kernel test
programs (user/cowtest.c, user/schedtest.c) print. Run inside WSL:

    python3 tests/run_tests.py            # all
    python3 tests/run_tests.py cow        # only tests whose name contains 'cow'

The upstream usertests regression suite is separate (harness/run_usertests.sh) because it takes minutes.
"""
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
from xv6run import Xv6  # noqa: E402

RESULTS = []


def test(name):
    def deco(fn):
        fn.test_name = name
        RESULTS.append((name, fn))
        return fn
    return deco


def run_cmd(cpus, cmd, timeout=300):
    with Xv6(cpus=cpus, build=False) as x:
        return x.run(cmd, timeout=timeout)


@test("boot_and_shell")
def t_boot():
    with Xv6(cpus=1, build=False) as x:
        assert "xv6 kernel is booting" in x.boot_log
        assert "hello" in x.run("echo hello")
        assert "README" in x.run("ls")


def _cowtest(cpus):
    out = run_cmd(cpus, "cowtest")
    fails = [l for l in out.splitlines() if l.startswith("FAIL")]
    assert not fails, "\n".join(fails)
    assert "cowtest: ALL PASSED" in out, out[-600:]
    n_pass = sum(1 for l in out.splitlines() if l.startswith("PASS"))
    assert n_pass >= 25, f"only {n_pass} checks ran"
    m = re.search(r"fork of a (\d+)-page heap used (\d+) pages", out)
    assert m and int(m.group(2)) < 40, f"fork cost: {m.group(0) if m else 'not printed'}"
    return out


@test("cow_1cpu")
def t_cow1():
    _cowtest(1)


@test("cow_3cpu_concurrent")
def t_cow3():
    _cowtest(3)


@test("cow_4cpu_repeat")  # races are probabilistic: run the suite a few more times on more CPUs
def t_cow4():
    for _ in range(3):
        _cowtest(4)


def _fairness(policy):
    out = run_cmd(1, f"schedtest {policy} 300", timeout=120)
    m = re.search(rf"FAIRNESS policy={policy} total_ticks=(\d+) max_rel_err_permille=(\d+)", out)
    assert m, out
    assert int(m.group(1)) >= 250, f"children only ran {m.group(1)} ticks in total"
    return int(m.group(2)), out


@test("sched_stride_is_proportional")
def t_stride():
    err, out = _fairness(1)
    assert err <= 50, f"max relative error {err / 10}% (limit 5%)\n{out}"


@test("sched_round_robin_ignores_weights")  # shows the metric discriminates: the original scheduler must NOT pass
def t_rr():
    err, out = _fairness(0)
    assert err >= 300, f"round robin unexpectedly fair? err {err / 10}%\n{out}"


@test("sched_stride_on_two_cpus_still_runs")  # on 2 CPUs with 3 busy children the policy must at least not break
def t_stride2():
    out = run_cmd(2, "schedtest 1 200", timeout=120)
    m = re.search(r"FAIRNESS policy=1 total_ticks=(\d+)", out)
    assert m and int(m.group(1)) > 0, out


def main():
    flt = sys.argv[1] if len(sys.argv) > 1 else ""
    subprocess.run(["make", "fs.img", "kernel/kernel"], cwd=os.path.join(HERE, "..", "xv6-riscv"), check=True,
                   stdout=subprocess.DEVNULL)
    failed = 0
    for name, fn in RESULTS:
        if flt and flt not in name:
            continue
        t0 = time.time()
        try:
            fn()
            print(f"[ ok ] {name:36s} {time.time() - t0:6.1f}s", flush=True)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"[FAIL] {name:36s} {time.time() - t0:6.1f}s\n       " + str(e).replace("\n", "\n       "), flush=True)
    print(f"{len(RESULTS)} tests, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
