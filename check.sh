#!/bin/bash
# Finds the newest stable Thunderbird and decides whether it needs a build.
set -euo pipefail

tag=$(gh release list --repo "$UPSTREAM" --limit 100 --exclude-drafts --exclude-pre-releases \
    --json tagName --jq '.[].tagName' \
  | grep -E '^THUNDERBIRD_[0-9]+(_[0-9]+)+$' | sort -V | tail -n 1)
version=${tag#THUNDERBIRD_}
version=${version//_/.}

last=$(gh release list --limit 1000 --json tagName --jq '.[].tagName' \
  | sed -n "s/^v${version//./\\.}-\([0-9]\+\)$/\1/p" | sort -n | tail -n 1)

if [ "$GITHUB_EVENT_NAME" = schedule ] && [ -n "$last" ]; then
  echo "Thunderbird $version is already built."
  exit
fi

# Fail before the long build, not after it
if [ "$PUBLISH" = true ] && [ "$HAS_SIGNING_KEY" != true ]; then
  echo "::error::There is no signing key yet, run setup-signing.sh first."
  exit 1
fi

echo "Building Thunderbird $version."
{
  echo "tag=$tag"
  echo "version=$version"
  echo "revision=$((${last:-0} + 1))"
} >> "$GITHUB_OUTPUT"
