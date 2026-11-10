#!/usr/bin/env bash
# Clone the upstream xv6-riscv (MIT, public) into ./xv6-riscv and record the base commit.
# Run inside WSL:  bash scripts/setup.sh
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$HERE"
if [ ! -d xv6-riscv/.git ]; then
  git clone --quiet https://github.com/mit-pdos/xv6-riscv.git xv6-riscv
fi
cd xv6-riscv
git rev-parse HEAD | tee "$HERE/BASE_COMMIT"
git log -1 --format='%ad %s' --date=short
echo "toolchain: $(riscv64-linux-gnu-gcc --version | head -1), $(qemu-system-riscv64 --version | head -1)"
