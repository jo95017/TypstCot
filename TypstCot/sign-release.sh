#!/bin/bash
# Signs, notarises and staples a zip made by build-release.sh.
# Usage: TypstCot/sign-release.sh <TypstCot-x.y.z.zip> <output directory>
#
# SIGN_IDENTITY is the SHA-1 of a "Developer ID Application" identity in the keychain.
# TypstCot.provisionprofile lets the app use iCloud, and belongs to that certificate.
# For Apple's notary service, set either NOTARY_PROFILE, saved with
# "xcrun notarytool store-credentials", or all three of NOTARY_KEY_FILE,
# NOTARY_KEY_ID and NOTARY_ISSUER.
#
# Separate from the build, which runs third-party code, so that code never has
# access to the certificate.
set -euo pipefail

input="$1"
name="$(basename "$input")"
[[ "$name" =~ ^TypstCot-[0-9]+(\.[0-9]+)+(-[a-z0-9.]+)?\.zip$ ]] || { echo "Unexpected file name: $name" >&2; exit 2; }
: "${SIGN_IDENTITY:?}"
if [[ -n "${NOTARY_PROFILE:-}" ]]; then
    notary=(--keychain-profile "$NOTARY_PROFILE")
else
    notary=(--key "${NOTARY_KEY_FILE:?}" --key-id "${NOTARY_KEY_ID:?}" --issuer "${NOTARY_ISSUER:?}")
fi

mkdir -p "$2"
output="$(cd "$2" && pwd)"
here="$(cd "$(dirname "$0")" && pwd)"
profile="$here/TypstCot.provisionprofile"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

ditto -x -k "$input" "$work"
app="$work/TypstCot/TypstCot.app"

security cms -D -i "$profile" -o "$work/profile.plist"
python3 -I "$here/release-entitlements.py" "$work/profile.plist" \
    "$here/../CotEditor/CotEditor-AdHoc.entitlements" "$SIGN_IDENTITY" "$work/release.entitlements"
cp "$profile" "$app/Contents/embedded.provisionprofile"
codesign --force --options runtime --timestamp --sign "$SIGN_IDENTITY" \
    --entitlements "$work/release.entitlements" "$app"
codesign --verify --deep --strict "$app"

ditto -c -k --keepParent "$app" "$work/notarise.zip"
xcrun notarytool submit "$work/notarise.zip" "${notary[@]}" --wait --timeout 2h \
    --output-format json | tee "$work/notary.json"
status="$(plutil -extract status raw "$work/notary.json")"
if [[ "$status" != Accepted ]]; then
    xcrun notarytool log "$(plutil -extract id raw "$work/notary.json")" "${notary[@]}" >&2 || true
    echo "Apple did not accept the app: $status" >&2
    exit 1
fi
xcrun stapler staple "$app"
spctl --assess --type execute --verbose "$app"

ditto -c -k --keepParent "$work/TypstCot" "$output/$name"
echo "$output/$name"
