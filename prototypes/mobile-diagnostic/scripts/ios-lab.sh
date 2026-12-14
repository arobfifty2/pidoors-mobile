#!/bin/bash
# Only run in a disposable Actions checkout. Leave the EAS profiles untouched.
set -euo pipefail
: "${RUNNER_TEMP:?missing runner temp directory}"
test ! -e ios
export NODE_BINARY="$(command -v node)"
unset SKIP_BUNDLING
template="$(npm pack --silent expo-template-bare-minimum@58.0.39)"
test "$(openssl dgst -sha512 -binary "$template" | openssl base64 -A)" = \
  'dwIhfLcSRdSYlsCbxrrIwvilE+CBYaP0zHhuJGqYHZdRZXfx7ksbgVsmVnE+f49MW8OgN5oZfXbyQbIMx2ORBQ=='
npx --no-install expo prebuild --platform ios --no-install --template "./$template"
printf 'export NODE_BINARY="%s"\n' "$NODE_BINARY" > ios/.xcode.env.local
(cd ios && pod install)
grep -F 'react-native-ble-plx (3.5.1)' ios/Podfile.lock

workspaces=(ios/*.xcworkspace)
test "${#workspaces[@]}" = 1
workspace="${workspaces[0]}"
scheme="$(basename "$workspace" .xcworkspace)"
tmp="$(mktemp -d "$RUNNER_TEMP/ios-lab.XXXXXX")"
xcodebuild -workspace "$workspace" -scheme "$scheme" \
  -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath "$tmp/build" ARCHS=arm64 ONLY_ACTIVE_ARCH=NO \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" build

apps=("$tmp"/build/Build/Products/Release-iphoneos/*.app)
test "${#apps[@]}" = 1
app="${apps[0]}"
plist="$app/Info.plist"
binary="$app/$(plutil -extract CFBundleExecutable raw "$plist")"
test "$(plutil -extract CFBundleSupportedPlatforms.0 raw "$plist")" = iPhoneOS
test "$(lipo -archs "$binary")" = arm64
test -n "$(plutil -extract NSBluetoothAlwaysUsageDescription raw "$plist")"
test -s "$app/main.jsbundle"
test ! -e "$app/embedded.mobileprovision"
test ! -e "$app/_CodeSignature"
if codesign -d "$app" 2>/dev/null; then
  echo "Unexpected signed bundle" >&2
  exit 1
fi
mkdir "$tmp/Payload"
ditto "$app" "$tmp/Payload/$(basename "$app")"
ipa="$PWD/PiDoors-Mobile-unsigned.ipa"
(cd "$tmp" && /usr/bin/zip -qry "$ipa" Payload)
unzip -tq "$ipa"
unzip -Z1 "$ipa" | grep -Ex 'Payload/[^/]+\.app/main\.jsbundle'
shasum -a 256 "$ipa"
