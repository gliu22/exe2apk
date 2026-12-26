#!/bin/bash
# Build the Android app without Gradle, using the SDK's own tools.
#
#   ./build.sh          build build/mygame.apk
#   ./build.sh test     also run the desktop test harness (writes build/frames/)
#
# Needs: the Android SDK (build-tools 34.0.0, platform android-34) and a JDK.
set -euo pipefail
cd "$(dirname "$0")"

if [ -z "${ANDROID_HOME:-}" ]; then
  [ -d "$HOME/Library/Android/sdk" ] && ANDROID_HOME="$HOME/Library/Android/sdk" || ANDROID_HOME="$HOME/Android/Sdk"
fi
SDK="$ANDROID_HOME"
BT="$SDK/build-tools/34.0.0"
ANDROID_JAR="$SDK/platforms/android-34/android.jar"
[ -z "${JAVA_HOME:-}" ] || export PATH="$JAVA_HOME/bin:$PATH"
unset JAVA_TOOL_OPTIONS

for f in "$BT/aapt2" "$BT/d8" "$BT/zipalign" "$BT/apksigner" "$ANDROID_JAR"; do
  [ -e "$f" ] || { echo "missing: $f" >&2; exit 1; }
done

command -v javac > /dev/null || { echo "no JDK found: set JAVA_HOME" >&2; exit 1; }

# a new folder for the compilers each time, so removed classes cannot linger
T="$(mktemp -d "${TMPDIR:-/tmp}/mygame.XXXXXX")"
mkdir -p "$T/classes" "$T/dex" "$T/desktop" "$T/res" build/frames

if [ "${1:-}" = "test" ]; then
  javac -nowarn -d "$T/desktop" $(find core/src desktop/src -name '*.java')
  mkdir -p assets
  # each group runs in its own program, at the same time; add a word here and a case in Checks for a new one
  mkdir -p build
  for group in rules screens order looks endings starts saves robot; do
    java -Djava.awt.headless=true -Xmx2g -cp "$T/desktop" local.mygame.desktop.Checks assets build/frames $group > "build/part-$group.log" 2>&1 &
    pids="${pids:-} $!"
  done
fi

mkdir -p build
javac -nowarn --release 11 -cp "$ANDROID_JAR" -d "$T/classes" $(find core/src android/src -name '*.java')
"$BT/d8" --release --lib "$ANDROID_JAR" --min-api 24 --output "$T/dex" $(find "$T/classes" -name '*.class')

mkdir -p android/res assets
"$BT/aapt2" compile --dir android/res -o "$T/res/res.zip"
"$BT/aapt2" link -o "$T/unsigned.apk" --manifest android/AndroidManifest.xml \
  -I "$ANDROID_JAR" -R "$T/res/res.zip" -A assets -0 mid -0 wav -0 mp3 -0 ogg -0 m4a --min-sdk-version 24 --target-sdk-version 34
(cd "$T/dex" && zip -q -j "$T/unsigned.apk" classes.dex)
"$BT/zipalign" -f 4 "$T/unsigned.apk" "$T/aligned.apk"

# A local test signing key, created once so later builds can update the app.
if [ ! -f debug.keystore ]; then
  keytool -genkeypair -keystore debug.keystore -storepass android -keypass android \
    -alias debug -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Local Debug"
fi
# the package is only signed once every part of the checks has passed
if [ "${1:-}" = "test" ]; then
  bad=0
  for pid in $pids; do wait "$pid" || bad=1; done
  cat build/part-*.log
  [ "$bad" = 0 ] || { echo "CHECKS FAILED: not signed" >&2; exit 1; }
  echo "ALL PASSED"
fi
"$BT/apksigner" sign --ks debug.keystore --ks-pass pass:android --key-pass pass:android \
  --out build/mygame.apk "$T/aligned.apk"
"$BT/apksigner" verify build/mygame.apk
echo "built build/mygame.apk"
