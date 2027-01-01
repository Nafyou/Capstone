#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/folio-rust" "$tmp/oracle.wasm"; rmdir "$tmp"' EXIT
rustc --edition=2021 -Dwarnings oracle.rs -o "$tmp/folio-rust"
(
  cd blood
  blood check
  blood test
  blood lint
  blood build --emit cdylib --target wasm32-unknown -o "$tmp/oracle.wasm"
)
node embed.mjs "$tmp/oracle.wasm" "${1:-}"
node compare.mjs "$tmp/oracle.wasm" "$tmp/folio-rust"
