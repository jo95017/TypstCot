#!/bin/bash
# Pushes a tested merge to GitHub. Run from a checkout of main.
# Usage: TypstCot/push-merge.sh <merge.bundle> <expected commit> <CotEditor tag>
#
# The tag alone decides the branch, so a beta can't reach main: stable releases go to
# "main", and betas, which are only ever rehearsals, to a throwaway branch "rehearsal".
set -euo pipefail

bundle="$1"
commit="$2"
tag="$3"

if [[ "$tag" =~ ^[0-9]+(\.[0-9]+)+$ ]]; then
    target="refs/heads/main" force=""
elif [[ "$tag" =~ ^[0-9]+(\.[0-9]+)+-[a-z0-9.]+$ ]]; then
    target="refs/heads/rehearsal" force="+"
else
    echo "Unexpected tag: $tag" >&2
    exit 2
fi

git fetch --quiet "$bundle" sync
if [[ -z "$commit" || "$(git rev-parse FETCH_HEAD)" != "$commit" ]]; then
    echo "Not the tested merge." >&2
    exit 1
fi
if ! git diff --quiet origin/main "$commit" -- .github TypstCot; then
    echo "The merge changes this fork's automation." >&2
    exit 1
fi

git push origin "$force$commit:$target"
