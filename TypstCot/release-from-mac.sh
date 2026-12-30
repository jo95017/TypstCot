#!/bin/bash
# Does on this Mac what GitHub normally does, for when GitHub has no Xcode machine free:
# merges a new CotEditor release if there is one, tests it, pushes it, then builds, signs
# and notarises the app and creates a draft release.
#
# Works in a temporary checkout of origin/main, so local changes are neither used nor
# touched. Asks before pushing and before creating the draft.
#
# Needs gh, a Developer ID certificate in the keychain, and a notary profile called
# TypstCot (or set NOTARY_PROFILE).
set -euo pipefail

export GH_REPO=jo95017/TypstCot
export NOTARY_PROFILE="${NOTARY_PROFILE:-TypstCot}"
cd "$(git rev-parse --show-toplevel)"

confirm() {
    read -r -p "$1 [y/N] " answer < /dev/tty
    [[ "$answer" == [yY] ]] || { echo "Stopped. Nothing more was changed."; exit 1; }
}

# Check everything the last steps need before spending time on the first ones.
SIGN_IDENTITY="$(security find-identity -v -p codesigning | awk '/Developer ID Application/ { print $2; exit }')"
export SIGN_IDENTITY
[[ -n "$SIGN_IDENTITY" ]] || { echo "No Developer ID Application certificate in the keychain." >&2; exit 1; }
xcrun notarytool history --keychain-profile "$NOTARY_PROFILE" > /dev/null
gh auth status > /dev/null

work="$(mktemp -d)"
export DERIVED_DATA="$work/derived"
cleanup() {
    git worktree remove --force "$work/source" 2> /dev/null || true
    rm -rf "$work"
}
trap cleanup EXIT

git fetch origin main
git worktree add --quiet --detach "$work/source" origin/main
tag="$(gh release view --repo coteditor/CotEditor --json tagName --jq .tagName)"
[[ "$tag" =~ ^[0-9]+(\.[0-9]+)+$ ]] || { echo "Unexpected tag: $tag" >&2; exit 1; }
git fetch --quiet https://github.com/coteditor/CotEditor.git "refs/tags/$tag:refs/tags/$tag"

repository="$PWD"
cd "$work/source"
if git merge-base --is-ancestor "$tag" HEAD; then
    echo "origin/main already includes CotEditor $tag."
else
    TypstCot/merge-upstream.sh "$tag"
    TypstCot/run-tests.sh
    confirm "CotEditor $tag is merged and passes its tests. Push it to main on GitHub?"
    git push origin HEAD:refs/heads/main
fi

TypstCot/build-release.sh "$work/unsigned"
TypstCot/sign-release.sh "$work"/unsigned/TypstCot-*.zip "$work/signed"
confirm "The app is signed and notarised. Create a draft release on GitHub?"
TypstCot/create-draft.sh "$work"/signed/TypstCot-*.zip "$(git rev-parse HEAD)"
cd "$repository"
