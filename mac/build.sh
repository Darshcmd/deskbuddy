#!/bin/sh
# Builds ~/Applications/deskbuddy.app
set -e
cd "$(dirname "$0")"
A=$HOME/Applications/deskbuddy.app; T=$(mktemp -d); I=$T/deskbuddy.iconset; mkdir "$I"
for n in 16 32 128 256 512; do sips -z $n $n ../phone/www/icons/deskbuddy-512.png --out "$I/icon_${n}x$n.png" >/dev/null; done
swiftc -O main.swift -o "$T/deskbuddy"
clang -O2 -fobjc-arc -arch arm64e -arch x86_64 -dynamiclib -framework AppKit -framework CoreWLAN nowplaying.m -o "$T/nowplaying.dylib"
rm -rf "$A"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
iconutil -c icns "$I" -o "$A/Contents/Resources/deskbuddy.icns"
mv "$T/deskbuddy" "$A/Contents/MacOS/"
mv "$T/nowplaying.dylib" "$A/Contents/Resources/"
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>org.deskbuddy.mac</string><key>CFBundleName</key><string>deskbuddy</string>
<key>CFBundleExecutable</key><string>deskbuddy</string><key>CFBundleIconFile</key><string>deskbuddy</string>
<key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>1.0</string>
<key>NSHighResolutionCapable</key><true/>
<key>NSBluetoothAlwaysUsageDescription</key><string>Reaches your tablet when there is no cable and no shared Wi-Fi.</string>
<key>NSAudioCaptureUsageDescription</key><string>Draws the music visualizer on the tablet. Nothing is recorded.</string>
<key>NSSpeechRecognitionUsageDescription</key><string>Turns what you say to the tablet into commands, on this Mac, offline.</string>
<key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
P
codesign --force -s - "$A"
rm -rf "$T"; echo "$A"
