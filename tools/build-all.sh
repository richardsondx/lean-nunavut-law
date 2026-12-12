#!/bin/sh
# Build the hand-written library (Basic, Index), then kernel-check
# every generated shard. A shard passes when `lake env lean <shard>`
# exits 0: every `by decide` theorem in it has been checked by the
# Lean kernel. Shards are checked one at a time: the machine has
# about 6 GB of memory and parallel shard checks run out of it.
set -e
cd "$(dirname "$0")/.."
export PATH="$HOME/.elan/bin:$PATH"
lake build NunavutLaw
for f in Gen/*.lean; do
  lake env lean "$f" && echo "PASS $f" || echo "FAIL $f"
done
echo "BUILD-ALL DONE"
