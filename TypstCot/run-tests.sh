#!/bin/bash
# Runs the package tests and the app's unit tests. Used by GitHub and release-from-mac.sh.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

# Some tests wait for animations, which never finish while the display is off.
caffeinate -u -t 5 &
caffeinate -d -w $$ &

failed=()
for package in Packages/*/; do
    echo "== $package"
    # Without the app's pins, SwiftPM picks newer grammars than the release was tested with.
    cp CotEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved "$package"
    swift test --package-path "$package" || failed+=("$package")
done

# These tests run inside the app. The throwaway ID keeps them off the settings of an installed copy.
echo "== App"
xcodebuild test -project CotEditor.xcodeproj -scheme CotEditor -testPlan Tests -only-testing:Tests \
    -destination 'platform=macOS,arch=arm64' -skipPackagePluginValidation -skipMacroValidation \
    ${DERIVED_DATA:+-derivedDataPath "$DERIVED_DATA"} \
    CODE_SIGN_IDENTITY=- CODE_SIGN_STYLE=Manual DEVELOPMENT_TEAM= PROVISIONING_PROFILE_SPECIFIER= \
    'PRODUCT_BUNDLE_IDENTIFIER=org.example.typstcot-test.$(PRODUCT_NAME:rfc1034identifier)' \
    'CODE_SIGN_ENTITLEMENTS=$(ENTITLEMENTS_$(PRODUCT_NAME:c99extidentifier))' \
    ENTITLEMENTS_CotEditor=CotEditor/CotEditor-AdHoc.entitlements || failed+=(App)
rm -rf "$HOME/Library/Containers/org.example.typstcot-test.CotEditor" || true

if (( ${#failed[@]} )); then
    echo "Tests failed in: ${failed[*]}" >&2
    exit 1
fi
