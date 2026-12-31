#!/bin/bash
# Does on this Mac what GitHub normally does, for when GitHub has no Xcode machine free:
# merges a new CotEditor release if there is one, tests it, pushes it, then builds, signs
# and notarises the app and creates a draft release.
#
# Works in a temporary checkout of origin/main, so local changes are neither used nor
# touched. Asks before pushing and before creating the draft.
#
# Less isolated than GitHub: tests and build plug-ins from CotEditor and its packages run
# as you, on the Mac that holds the certificate. Each stage therefore gets a fresh checkout
# of one recorded commit, and only signing is told which certificate to use. For real
# isolation, use the GitHub workflow.
#
# Needs gh, a Developer ID certificate in the keychain, and a notary profile called
# TypstCot (or set NOTARY_PROFILE).
set -euo pipefail

repository_name=jo95017/TypstCot
notary_profile="${NOTARY_PROFILE:-TypstCot}"
unset NOTARY_PROFILE SIGN_IDENTITY
cd "$(git rev-parse --show-toplevel)"

confirm() {
    read -r -p "$1 [y/N] " answer < /dev/tty
    [[ "$answer" == [yY] ]] || { echo "Stopped. Nothing more was changed."; exit 1; }
}

# Check everything the last steps need before spending time on the first ones.
identity="$(security find-identity -v -p codesigning | awk '/Developer ID Application/ { print $2; exit }')"
[[ -n "$identity" ]] || { echo "No Developer ID Application certificate in the keychain." >&2; exit 1; }
xcrun notarytool history --keychain-profile "$notary_profile" > /dev/null
gh auth status > /dev/null

repository="$PWD"
work="$(mktemp -d)"
cleanup() {
    cd "$repository"
    for stage in merge test build sign; do
        git -C "$repository" worktree remove --force "$work/$stage" 2> /dev/null || true
    done
    rm -rf "$work"
}
trap cleanup EXIT

# Gives a stage its own clean checkout, so that it doesn't pick up leftovers from an earlier one.
# This is no defence against hostile code, which could also change the shared Git folder: see above.
checkout() {
    git -C "$repository" worktree add --quiet --detach "$work/$1" "$2"
    cd "$work/$1"
}

git fetch origin main
main="$(git rev-parse origin/main)"
tag="$(gh release view --repo coteditor/CotEditor --json tagName --jq .tagName)"
[[ "$tag" =~ ^[0-9]+(\.[0-9]+)+$ ]] || { echo "Unexpected tag: $tag" >&2; exit 1; }
git fetch --quiet https://github.com/coteditor/CotEditor.git "refs/tags/$tag:refs/tags/$tag"

commit="$main"
if git merge-base --is-ancestor "$tag" "$main"; then
    echo "origin/main already includes CotEditor $tag."
else
    checkout merge "$main"
    TypstCot/merge-upstream.sh "$tag"
    # Recorded before any merged code runs. Everything below uses exactly this commit.
    commit="$(git rev-parse HEAD)"
    git diff --quiet "$main" "$commit" -- .github TypstCot \
        || { echo "The merge changes this fork's automation." >&2; exit 1; }

    checkout test "$commit"
    DERIVED_DATA="$work/test-derived" TypstCot/run-tests.sh
    confirm "CotEditor $tag is merged and passes its tests. Push it to main on GitHub?"
    git -C "$repository" push origin "$commit:refs/heads/main"
fi

checkout build "$commit"
DERIVED_DATA="$work/build-derived" TypstCot/build-release.sh "$work/unsigned"

checkout sign "$commit"
SIGN_IDENTITY="$identity" NOTARY_PROFILE="$notary_profile" \
    TypstCot/sign-release.sh "$work"/unsigned/TypstCot-*.zip "$work/signed"
confirm "The app is signed and notarised. Create a draft release on GitHub?"
GH_REPO="$repository_name" TypstCot/create-draft.sh "$work"/signed/TypstCot-*.zip "$commit" "$tag"
cd "$repository"
