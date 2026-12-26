#!/bin/sh
# Builds deskbuddy.apk without Gradle. ANDROID_SDK holds build-tools/34.0.0 and platforms/android-28.
set -e
cd "$(dirname "$0")"
SDK=${ANDROID_SDK:-$HOME/.local/share/deskbuddy/android-sdk}
BT=$SDK/build-tools/34.0.0; JAR=$SDK/platforms/android-28/android.jar; KEY=$HOME/.config/deskbuddy/android.keystore
rm -rf build; mkdir -p build/classes
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -o build/base.apk -I "$JAR" --manifest AndroidManifest.xml --java build/gen build/res.zip
javac -nowarn -source 8 -target 8 -bootclasspath "$JAR:$BT/core-lambda-stubs.jar" -d build/classes $(find src build/gen -name '*.java')
"$BT/d8" --release --min-api 24 --lib "$JAR" --output build $(find build/classes -name '*.class')
(cd build && zip -q base.apk classes.dex)
"$BT/zipalign" -f 4 build/base.apk build/aligned.apk
[ -f "$KEY" ] || keytool -genkeypair -keystore "$KEY" -storepass deskbuddy -alias deskbuddy -keyalg RSA -validity 20000 -dname CN=deskbuddy
"$BT/apksigner" sign --ks "$KEY" --ks-pass pass:deskbuddy --out deskbuddy.apk build/aligned.apk
echo "$PWD/deskbuddy.apk"
