#!/bin/bash
# Usage: sign.sh <unsigned.apk> <signed.apk>
# Expects the keystore (base64) in SIGNING_KEY and its password in SIGNING_PASSWORD.
set -euo pipefail

tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -n 1)
folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT

base64 --decode <<< "$SIGNING_KEY" > "$folder/key.p12"
"$tools/zipalign" -P 16 4 "$1" "$folder/aligned.apk"
"$tools/apksigner" sign --ks "$folder/key.p12" --ks-pass env:SIGNING_PASSWORD --out "$2" "$folder/aligned.apk"
"$tools/apksigner" verify --print-certs "$2"
rm -f "$2.idsig"
