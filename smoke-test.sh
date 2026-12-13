#!/bin/bash
# Installs the app on a running emulator and checks that it starts.
set -euo pipefail

app=io.github.dotnomi.driftglass
tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -n 1)
mkdir -p smoke-test

# Throwaway key, the real one is only used for the release
keytool -genkeypair -keystore smoke-test/test.p12 -storetype PKCS12 -storepass driftglass \
  -alias test -keyalg RSA -dname "CN=Test" 2> /dev/null
"$tools/zipalign" -f -P 16 4 "$1" smoke-test/aligned.apk
"$tools/apksigner" sign --ks smoke-test/test.p12 --ks-pass pass:driftglass \
  --out smoke-test/test.apk smoke-test/aligned.apk

adb install -r smoke-test/test.apk
rm smoke-test/*.p12 smoke-test/*.apk*

# The small test image doesn't draw anything by default, which leaves the screenshots black
adb shell setprop debug.hwui.drawing_enabled 1

start_app() {
  adb logcat -c
  adb shell monkey -p "$app" -c android.intent.category.LAUNCHER 1 > /dev/null 2>&1
  sleep 20
  adb logcat -d > "smoke-test/$1.log"
  adb exec-out screencap -p > "smoke-test/$1.png"

  if ! adb shell pidof "$app" > /dev/null; then
    echo "::error::The app is not running ($1)"
    grep -A 30 "FATAL EXCEPTION" "smoke-test/$1.log" || true
    exit 1
  fi
}

adb shell cmd uimode night no
start_app light
adb shell am force-stop "$app"
adb shell cmd uimode night yes
start_app dark
echo "The app starts."
