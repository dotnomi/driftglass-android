#!/bin/bash
# Usage: VERSION=26.0 REVISION=1 build.sh <thunderbird checkout> <output.apk>
# Discards all changes in the checkout.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
source=$(cd "$1" && pwd)
output=$(realpath "$2")

build() {
  git -C "$source" reset --quiet --hard
  git -C "$source" clean --quiet --force -d
  "$here/apply.py" "$source" --version "$VERSION" --revision "$REVISION" \
    --skipped "$(dirname "$output")/skipped.md" "$@" || return
  (cd "$source" && ./gradlew :app-thunderbird:assembleFossRelease)
}

if ! build; then
  echo "::warning::The full theme doesn't build with this version, trying without code changes."
  build --simple
fi

cp "$source"/app-thunderbird/build/outputs/apk/foss/release/*-unsigned.apk "$output"
