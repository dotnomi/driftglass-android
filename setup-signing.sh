#!/bin/bash
# Creates the signing key, stores it as secrets of the GitHub repository and
# starts the automatic builds.
#
# Android only installs an update when it is signed with the same key as the
# installed app. Keep a backup of the folder below.
set -euo pipefail

repository=${1:-dotnomi/driftglass-android}
folder=${XDG_DATA_HOME:-$HOME/.local/share}/driftglass-signing
key=$folder/key.p12
password=$folder/password.txt

umask 077
mkdir -p "$folder"

if [ -e "$key" ]; then
  echo "Using the existing key in $folder"
else
  openssl rand -hex 32 > "$password"
  keytool -genkeypair -keystore "$key" -storetype PKCS12 -storepass:file "$password" \
    -alias driftglass -keyalg RSA -keysize 4096 -validity 10950 -dname "CN=Driftglass"
fi

base64 --wrap=0 "$key" | gh secret set SIGNING_KEY --repo "$repository"
tr -d '\n' < "$password" | gh secret set SIGNING_PASSWORD --repo "$repository"

gh workflow enable build.yml --repo "$repository"
gh workflow run build.yml --repo "$repository"

echo
echo "Done. Back up this folder, without it there are no more updates:"
echo "$folder"
