#!/bin/bash
# Creates a draft release on GitHub from a signed zip. Publishing it is a manual step.
# Usage: TypstCot/create-draft.sh <TypstCot-x.y.z.zip> <commit> [CotEditor tag]     (needs GH_REPO)
set -euo pipefail

zip="$1"
commit="$2"
: "${GH_REPO:?}"
[[ "$(basename "$zip")" =~ ^TypstCot-([0-9]+(\.[0-9]+)+(-[a-z0-9.]+)?)\.zip$ ]] || { echo "Unexpected file name: $zip" >&2; exit 2; }
version="${BASH_REMATCH[1]}"

# The version comes from the built app. It must be the release that was asked for, or a beta
# that calls itself stable would lose its warning below.
expected="${3:-$version}"
[[ "$version" == "$expected" ]] || { echo "The app is version $version, not $expected." >&2; exit 1; }

# Only stable versions are for publishing. A beta comes from a rehearsal of the workflow.
prefix="v$version-typst."
title="TypstCot $version"
options=()
if [[ "$version" == *-* ]]; then
    prefix="rehearsal-$version."
    title="REHEARSAL, do not publish: TypstCot $version"
    options=(--prerelease)
fi

count="$(gh release list --limit 200 --json tagName \
    --jq "[.[] | select(.tagName | startswith(\"$prefix\"))] | length")"
tag="$prefix$((count + 1))"

gh release create "$tag" "$zip" --draft --target "$commit" --title "$title" ${options[@]+"${options[@]}"} --notes-file - <<NOTES
TypstCot is an unofficial fork of [CotEditor](https://coteditor.com) that adds support for Typst. This build is based on [CotEditor $version](https://github.com/coteditor/CotEditor/releases/tag/$version). It is not made or endorsed by the CotEditor project.

The app is signed and has been notarised by Apple. To install it, unzip the download and drag TypstCot to Applications.

It has its own settings and can be installed alongside CotEditor. Needs macOS 26 or later.

**Known limit.** "Keep a copy in iCloud" in the settings doesn't work and says iCloud Drive is not available. It needs an Apple permission that this build doesn't have.

SHA-256: \`$(shasum -a 256 "$zip" | cut -d' ' -f1)\`
NOTES
