#!/usr/bin/env bash
# Fetch the fonts from their original sources on the runner. They are NEVER committed and NEVER uploaded as an
# artifact: the Switzer licence (ITF FFL v2.0, section 02) forbids making the font files available on public servers.
# Usage: bash tools/fetch_fonts.sh DIR
set -euo pipefail
D=$1; mkdir -p "$D"; T=$(mktemp -d)
curl -sSL -o "$T/sw.zip" https://api.fontshare.com/v2/fonts/download/switzer
unzip -q -o "$T/sw.zip" -d "$T/sw"
for w in Regular Medium Semibold Bold; do
  f=$(find "$T/sw" -iname "Switzer-$w.woff2" | head -1); cp "$f" "$D/Switzer-$w.woff2"
done
G=https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexsansarabic
for w in Medium SemiBold Bold; do curl -sSL -o "$D/IBMPlexSansArabic-$w.ttf" "$G/IBMPlexSansArabic-$w.ttf"; done
curl -sSL -o "$D/OFL-plex.txt" "$G/OFL.txt"
ls -la "$D"; sha256sum "$D"/* | sed 's/^/font sha256 /'
head -c 300 "$D/OFL-plex.txt"; echo
rm -rf "$T"
