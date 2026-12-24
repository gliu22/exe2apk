#!/bin/bash
# Try the app on an emulator or a phone with USB debugging: start, pause, kill, reopen, several screen sizes.
#
#   bash phone_check.sh build/mygame.apk local.mygame [output folder]
#
# Look at the pictures afterwards. It changes the screen size on an emulator only, and puts it back.
set -uo pipefail
APK=$1; APP=$2; OUT=${3:-build/phone}
ADB="${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb"
mkdir -p "$OUT"
[ "$("$ADB" get-state 2>/dev/null)" = device ] || { echo "no single phone or emulator found (adb devices)"; exit 1; }
"$ADB" install -r "$APK" || exit 1
"$ADB" logcat -c
start() { "$ADB" shell am start -W -n "$APP/.MainActivity" > /dev/null; sleep 4; }
shot() { "$ADB" exec-out screencap -p > "$OUT/$1.png"; echo "  $OUT/$1.png"; }
bad=0
alive() { [ -n "$("$ADB" shell pidof "$APP")" ] || { echo "NOT RUNNING after: $1"; bad=1; }; }
start; alive start; shot start
# Android's own random touches, kept inside the app; the seed makes a crash repeatable
"$ADB" shell monkey -p "$APP" -s 7 --throttle 60 --pct-syskeys 0 --pct-anyevent 0 1500 > "$OUT/monkey.txt" 2>&1 || true
start; alive "1500 random touches"; shot touched
"$ADB" shell input keyevent HOME; sleep 2; start; alive "home and back"; shot back
"$ADB" shell input keyevent HOME; sleep 2; "$ADB" shell am kill "$APP"; start; alive "closed by Android and reopened"; shot reopened
if [ "$("$ADB" shell getprop ro.kernel.qemu | tr -d '\r')" = 1 ] || [ "$("$ADB" shell getprop ro.boot.qemu | tr -d '\r')" = 1 ]; then
  for size in 1080x1920 1080x2400 1600x2560; do
    "$ADB" shell wm size $size; sleep 1; "$ADB" shell am force-stop "$APP"; start; alive "screen $size"; shot "size-$size"
  done
  "$ADB" shell wm size reset
fi
"$ADB" logcat -d -s AndroidRuntime:E > "$OUT/crashes.txt"
grep -q FATAL "$OUT/crashes.txt" && { echo "CRASHES: $OUT/crashes.txt"; bad=1; }
[ $bad = 0 ] && echo "no crash found; now look at the pictures"
exit $bad
