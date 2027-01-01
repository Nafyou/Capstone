#!/usr/bin/env bash
# Linux: restore the local browser OCR assets without installing or running package scripts.
set -euo pipefail
cd "$(dirname "$0")"
base="$PWD"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cd "$d"
fetch() { curl --proto '=https' -fLsS --retry 2 --max-time 90 -o "$1" "$2"; }
fetch js.tgz https://registry.npmjs.org/tesseract.js/-/tesseract.js-6.0.1.tgz
fetch core.tgz https://registry.npmjs.org/tesseract.js-core/-/tesseract.js-core-6.0.0.tgz
sha512sum -c <<'HASH'
fec3ef32fac2b60c673510a36d361bafb051bb4c9f583b0c650d9afd3e5a37f2f5b7cc1440dead4d6bfaa7a170ce9a04040d23acdd940f6497e1040545da036c  js.tgz
d509dc9bff6828cef182b417657341f8d461d7daa25c687196b47c13015b2b949a51b3d99d2e4e32d3ff821b6a7dddb786caf566f65b6637ae00670cc5dfe8a0  core.tgz
HASH
mkdir vendor
for file in {worker,tesseract}.min.js{,.LICENSE.txt}; do
  tar -xOzf js.tgz "package/dist/$file" > "vendor/$file"
done
tar -xOzf js.tgz package/LICENSE.md > vendor/tesseract-LICENSE.md
tar -xOzf core.tgz package/LICENSE > vendor/core-LICENSE.txt
tar -xOzf core.tgz package/tesseract-core-lstm.wasm.js > vendor/tesseract-core-lstm.wasm.js
fetch vendor/eng.traineddata https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/eng.traineddata
cp "$base/eng-copyright.txt" vendor/
(cd vendor && sha256sum -c "$base/vendor.sha256")
mkdir -p "$base/dist/vendor"
cp vendor/* "$base/dist/vendor/"
