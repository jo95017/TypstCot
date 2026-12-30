#!/bin/bash
# Builds an ad-hoc signed TypstCot.app and zips it with the licence.
# sign-release.sh turns the result into a signed, notarised release.
# Usage: TypstCot/build-release.sh <output directory>
set -euo pipefail

mkdir -p "$1"
output="$(cd "$1" && pwd)"
cd "$(git rev-parse --show-toplevel)"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
stage="$work/TypstCot"
app="$stage/TypstCot.app"

xcodebuild build -quiet -project CotEditor.xcodeproj -scheme CotEditor -configuration Release \
    -destination 'generic/platform=macOS' -derivedDataPath "${DERIVED_DATA:-$work/derived}" \
    -skipPackagePluginValidation -skipMacroValidation \
    CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER= \
    CODE_SIGN_ENTITLEMENTS_SUFFIX=-AdHoc

mkdir -p "$stage"
ditto "${DERIVED_DATA:-$work/derived}/Build/Products/Release/CotEditor.app" "$app"
python3 -I TypstCot/rename-app.py "$app"

# Renaming invalidates the outer signature only; nested code is untouched.
codesign --force --sign - --entitlements CotEditor/CotEditor-AdHoc.entitlements "$app"
codesign --verify --deep --strict "$app"

cp LICENSE "$stage/LICENSE.txt"
version="$(/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' "$app/Contents/Info.plist")"
ditto -c -k --keepParent "$stage" "$output/TypstCot-$version.zip"
echo "$output/TypstCot-$version.zip"
