# xv6-riscv kernel lab: copy-on-write fork and a proportional-share scheduler

Modifications to MIT's teaching OS [xv6-riscv](https://github.com/mit-pdos/xv6-riscv) (base commit in
`BASE_COMMIT`), built and tested under QEMU in WSL. This is **not an OS written from scratch**: it is two kernel
features added to an existing small kernel, plus tests. All results below are from QEMU (`virt`, software
emulation), not real hardware.

The changes are in `patches/xv6-cow-stride.patch` (applies cleanly to the base commit; 17 files, about 840
lines added). `xv6-riscv/` is the patched working tree.

## What was built

**Copy-on-write fork** (`kernel/kalloc.c`, `vm.c`, `trap.c`, `riscv.h`)
- Per-physical-page reference counts in the allocator; `kfree` frees only when the count reaches zero.
- `uvmcopy` shares pages instead of copying: writable pages become read-only plus a `PTE_COW` software bit in
  both parent and child, with one more reference.
- A store page fault is resolved by `cowfault`: copy into a private page, or, if this is the last reference, just
  make the page writable again.
- `copyout` resolves COW pages itself, because the kernel writes user memory directly with no hardware fault
  (`read()`, pipes). Writes to genuinely read-only text still kill the process.

**Stride scheduler** (`kernel/proc.c`, `param.h`)
- Deterministic proportional share: each process has `tickets`; the runnable process with the smallest `pass` runs
  one timer quantum, then its pass advances by `STRIDE1 / tickets`. A global virtual time clamps processes that were
  asleep or are new so they cannot bank credit.
- Switchable at run time with `schedctl()`, so round robin (the original) and stride can be compared in one boot.
- New syscalls: `memstat`, `settickets`, `getcputicks`, `schedctl`.

Upstream xv6 **already had lazy allocation** (`vmfault` in `usertrap`); I did not write it. `cowtest` tests that
lazy and copy-on-write allocation interact correctly.

## Results (QEMU)

**Copy-on-write** (`user/cowtest.c`, 25+ checks, passes on 1, 3 and 4 CPUs, repeated):
- fork of a process with a 256-page heap used **7 pages** (a copying fork needs 256+); all memory returns when
  the child exits.
- a child touching 10 heap pages caused 11 page copies (the extra one is its stack); the parent's later writes
  need zero copies and are served by re-enabling write in place.
- kernel `read()` into a shared page is resolved correctly; nested forks, `.data`/`.bss`/stack, `sbrk` shrink, lazy
  pages, 300 fork/write/exit cycles (no leak), and six concurrent writers on shared pages all pass.

**Scheduler fairness** (`user/schedtest.c`; 1 CPU, three CPU-bound children with 10/20/40 tickets, 300 ticks):

| scheduler | child shares | entitled | worst relative error |
|---|---|---|---|
| stride | 14.3% / 28.7% / 56.8% | 14.2% / 28.5% / 57.1% | **0.7%** |
| round robin (original) | 33.3% / 33.3% / 33.3% | same | 134.5% |

**Regression**: the full upstream `usertests` suite prints `ALL TESTS PASSED` on 3 CPUs and on 1 CPU against the
modified kernel. It prints four `usertrap(): unexpected scause 0xf` lines; the unmodified base commit prints the
identical lines (same pids, same addresses; `results/usertests_baseline_cpus3.txt`), so they come from tests that
deliberately crash child processes.

`tests/run_tests.py` (7 end-to-end tests) passes.

## Bugs found while building it

- My own test assumed `wait()` returns a specific child; it returns whichever exits first. That made a correct
  kernel look broken for the concurrent-writers test until I fixed the test.
- (Also in tests: signed `char` overflow in a pattern check, and a static-function-address link error. No kernel
  bugs were found by the tests; the kernel passed once the tests were correct.)

## Limits and caveats

- **Timer tick changed**: `TIMER_INTERVAL` is 100000 cycles (10 ms) instead of upstream's 1000000 (100 ms) so
  fairness runs finish in seconds. `sleep`/`pause` units are therefore 10x shorter than upstream's.
- **Fairness is a single-CPU result.** With several CPUs and few busy processes they just run in parallel. Each CPU
  picks the minimum-pass process independently, so multi-CPU proportional share is approximate and not measured.
- The stride scheduler scans all 64 process slots on every scheduling decision (O(NPROC)); fine for xv6, not a
  scalable design. No priority inheritance, no I/O-bound boost beyond the virtual-time clamp.
- COW reference counts share the allocator's global lock; no swap; QEMU software emulation only, never on hardware.
- The COW counters behind `memstat` are racy diagnostics, not exact under heavy concurrency.
- Test thresholds (for example "fork uses fewer than 40 pages", "copies within k..k+6") are loose by design
  because the child's own stack and data writes add a few copies.

## Run

```bash
bash scripts/setup.sh                    # clone upstream into ./xv6-riscv (already done)
python3 tests/run_tests.py               # 7 end-to-end tests (needs QEMU + riscv64 toolchain in WSL)
bash harness/run_sched.sh 300            # stride vs round robin fairness table
bash harness/run_usertests.sh            # full upstream regression on 3 and 1 CPUs (about 6 minutes)
bash scripts/baseline_usertests.sh       # same suite on the unmodified base commit
bash scripts/export_patch.sh             # regenerate patches/xv6-cow-stride.patch
```

## Phrasing rules (for the resume)

- Safe: "Added copy-on-write fork (page reference counts, COW PTE bit, fault handler, copyout path) and a stride
  proportional-share scheduler to xv6-riscv; tested under QEMU with in-kernel tests and the full upstream
  usertests suite; stride scheduler gave CPU shares within 1% of ticket entitlement vs round robin's up to 134% error."
- Say "xv6" and "QEMU". Do not claim an OS written from scratch, real-hardware results, multi-CPU fairness, or
  that lazy allocation was implemented here (upstream had it).
