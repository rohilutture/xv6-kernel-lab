#!/usr/bin/env bash
# Export all kernel/user changes (including new files) as a single patch against the recorded upstream commit.
#   bash scripts/export_patch.sh      -> patches/xv6-cow-stride.patch
# Apply to a fresh checkout:   git clone https://github.com/mit-pdos/xv6-riscv && cd xv6-riscv && git checkout $(cat ../BASE_COMMIT) && git apply ../patches/xv6-cow-stride.patch
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/local/bin
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$HERE/patches"
cd "$HERE/xv6-riscv"
# only source files: skip build products
git add -N user/cowtest.c user/schedtest.c
git diff --no-color -- Makefile kernel user > "$HERE/patches/xv6-cow-stride.patch"
git diff --stat -- Makefile kernel user | tail -20
echo "wrote $HERE/patches/xv6-cow-stride.patch ($(wc -l < "$HERE/patches/xv6-cow-stride.patch") lines)"
