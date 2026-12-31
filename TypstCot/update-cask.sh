#!/bin/bash
# Points the Homebrew cask at the latest published release. Drafts and pre-releases never count.
# Usage: TypstCot/update-cask.sh <typstcot.rb>     (needs GH_REPO)
set -euo pipefail

cask="$1"
: "${GH_REPO:?}"

release="$(gh release view --json tagName,assets)"
tag="$(jq -r .tagName <<< "$release")"
[[ "$tag" =~ ^v([0-9]+(\.[0-9]+)+)-typst\.([0-9]+)$ ]] || { echo "Unexpected tag: $tag" >&2; exit 1; }
version="${BASH_REMATCH[1]}"
build="${BASH_REMATCH[3]}"

# GitHub works out the digest itself when the file is uploaded.
digest="$(jq -r --arg name "TypstCot-$version.zip" '.assets[] | select(.name == $name) | .digest' <<< "$release")"
[[ "$digest" =~ ^sha256:([0-9a-f]{64})$ ]] || { echo "No checksum for TypstCot-$version.zip in $tag." >&2; exit 1; }
checksum="${BASH_REMATCH[1]}"

updated="$(sed -E \
    -e "s/^  version \"[^\"]*\"$/  version \"$version,$build\"/" \
    -e "s/^  sha256 \"[^\"]*\"$/  sha256 \"$checksum\"/" "$cask")"
if ! grep -qxF "  version \"$version,$build\"" <<< "$updated" || ! grep -qxF "  sha256 \"$checksum\"" <<< "$updated"; then
    echo "Could not find the version and checksum lines in $cask." >&2
    exit 1
fi
printf '%s\n' "$updated" > "$cask"
echo "TypstCot $version ($tag)"
