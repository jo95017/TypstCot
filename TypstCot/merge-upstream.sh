#!/bin/bash
# Merges a CotEditor release tag into the current branch.
# Usage: TypstCot/merge-upstream.sh 7.2.1   (needs a clean tree with the tag already fetched)
# Add --rehearsal to allow a beta, for a merge that will not go to main.
# Exits non-zero, listing the files, if a conflict needs a person.
set -euo pipefail

tag="$1"
beta='(-[a-z0-9.]+)?'
[[ "${2:-}" == --rehearsal ]] || beta=''
if [[ ! "$tag" =~ ^[0-9]+(\.[0-9]+)+$beta$ ]]; then
    echo "Not a stable release tag: $tag" >&2
    exit 2
fi
cd "$(git rev-parse --show-toplevel)"

git merge --no-ff --no-commit "refs/tags/$tag" || true
git rev-parse -q --verify MERGE_HEAD > /dev/null || { echo "The merge did not start." >&2; exit 1; }

# This fork's own GitHub setup and README always win: upstream's are for upstream.
git rm -rq --cached --ignore-unmatch .github
rm -rf .github
git checkout HEAD -- .github README.md

# The version pins conflict every time: take upstream's, plus the Typst grammar.
pins="CotEditor.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
python3 -I - "$pins" "$tag" <<'PY'
import json, subprocess, sys

path, tag = sys.argv[1:]

def load(ref):
    return json.loads(subprocess.check_output(["git", "show", f"{ref}:{path}"]))

merged = load(f"refs/tags/{tag}")
typst = [pin for pin in load("HEAD")["pins"] if pin["identity"] == "tree-sitter-typst"]
assert len(typst) == 1, "the Typst grammar pin is missing"
merged["pins"] = sorted(merged["pins"] + typst, key=lambda pin: pin["identity"])

with open(path, "w") as file:
    json.dump(merged, file, indent=2, separators=(",", " : "), ensure_ascii=False)
    file.write("\n")
PY
git add "$pins"

conflicts="$(git diff --name-only --diff-filter=U)"
if [[ -n "$conflicts" ]]; then
    printf 'Conflicts need resolving by hand:\n%s\n' "$conflicts" >&2
    exit 1
fi

git commit -q -m "Merge CotEditor $tag" -m "[skip ci]"
git log -1 --oneline
