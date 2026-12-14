#!/usr/bin/env bash
# Fetch the OGP fonts. They are gitignored, so a fresh clone needs this once.
# Instrument Serif / Instrument Sans: SIL Open Font License 1.1
# Geist Mono: SIL Open Font License 1.1
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/assets/fonts"
mkdir -p "$DIR"

fetch() {
  local url="$1" out="$2"
  if [ -s "$DIR/$out" ]; then
    echo "have $out"
    return
  fi
  echo "fetching $out"
  curl -fsSL "$url" -o "$DIR/$out"
}

fetch "https://github.com/google/fonts/raw/main/ofl/instrumentserif/InstrumentSerif-Regular.ttf" "InstrumentSerif-Regular.ttf"
fetch "https://github.com/google/fonts/raw/main/ofl/instrumentsans/InstrumentSans%5Bwdth%2Cwght%5D.ttf" "InstrumentSans-Variable.ttf"
fetch "https://github.com/vercel/geist-font/raw/main/packages/next/dist/fonts/geist-mono/GeistMono-Regular.ttf" "GeistMono-Regular.ttf"

echo "done: $DIR"
