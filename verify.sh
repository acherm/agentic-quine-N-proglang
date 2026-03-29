#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

python3 "$ROOT/relay.py" > "$TMPDIR/relay.rb"
ruby "$TMPDIR/relay.rb" > "$TMPDIR/relay.js"
node "$TMPDIR/relay.js" > "$TMPDIR/relay.py"

cmp -s "$ROOT/relay.rb" "$TMPDIR/relay.rb"
cmp -s "$ROOT/relay.js" "$TMPDIR/relay.js"
cmp -s "$ROOT/relay.py" "$TMPDIR/relay.py"

printf '%s\n' 'verified: Python -> Ruby -> JavaScript -> Python'
