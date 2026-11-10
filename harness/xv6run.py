"""Drive xv6 under QEMU through its serial console.

    from xv6run import Xv6
    with Xv6(cpus=1) as x:
        out = x.run("cowtest")          # returns what the command printed (echo and prompt stripped)

Boots `make qemu` in the xv6 tree, waits for the shell prompt, sends commands, and waits for the next prompt.
QEMU is killed on exit. Pure stdlib; run it under WSL where the riscv toolchain and qemu live.
"""
from __future__ import annotations

import os
import queue
import re
import signal
import subprocess
import threading
import time

XV6_DIR = os.environ.get("XV6_DIR", os.path.join(os.path.dirname(__file__), "..", "xv6-riscv"))
PROMPT = re.compile(r"\n\$ $")


class Xv6Timeout(RuntimeError):
    pass


class Xv6:
    def __init__(self, cpus: int = 1, build: bool = True, boot_timeout: float = 120.0, extra_make: list[str] | None = None):
        self.dir = os.path.abspath(XV6_DIR)
        self.cpus = cpus
        self.buf = ""
        self.q: queue.Queue[str] = queue.Queue()
        make = ["make", f"CPUS={cpus}"] + (extra_make or [])
        if build:
            subprocess.run(make, cwd=self.dir, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        self.proc = subprocess.Popen(make + ["qemu"], cwd=self.dir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, bufsize=0, preexec_fn=os.setsid)
        threading.Thread(target=self._reader, daemon=True).start()
        self.boot_log = self._wait_prompt(boot_timeout)

    def _reader(self):
        fd = self.proc.stdout.fileno()
        while True:
            try:
                data = os.read(fd, 4096)
            except OSError:
                break
            if not data:
                break
            self.q.put(data.decode("utf-8", "replace"))
        self.q.put("")  # EOF marker

    def _wait_prompt(self, timeout: float) -> str:
        end = time.time() + timeout
        while True:
            if PROMPT.search("\n" + self.buf) or re.search(r"(^|\n)\$ $", self.buf):
                out, self.buf = self.buf, ""
                return out
            left = end - time.time()
            if left <= 0:
                raise Xv6Timeout(f"no shell prompt within {timeout}s; tail of output:\n{self.buf[-800:]}")
            try:
                chunk = self.q.get(timeout=min(left, 0.5))
            except queue.Empty:
                continue
            if chunk == "":
                raise RuntimeError(f"QEMU exited; output:\n{self.buf[-1500:]}")
            self.buf += chunk

    def run(self, cmd: str, timeout: float = 120.0) -> str:
        """Run one shell command; return its output with the echoed command line and the next prompt removed."""
        self.proc.stdin.write((cmd + "\n").encode())
        self.proc.stdin.flush()
        raw = self._wait_prompt(timeout)
        lines = raw.replace("\r", "").split("\n")
        if lines and lines[0].strip().endswith(cmd.strip()):  # drop the echoed command
            lines = lines[1:]
        body = "\n".join(lines)
        return re.sub(r"\$ $", "", body).strip("\n")

    def close(self):
        try:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.proc.wait()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
