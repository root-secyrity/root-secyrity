#!/usr/bin/env bash
# Publish the public profile branch from the generator branch.
#
#   main     = what github.com shows: README.md + assets/*.svg (+ .gitignore)
#   tooling  = everything else: build.py, verify.py, repos.json, preview.html, ...
#
# The working tree stays on `tooling`; this script builds main's tree through a
# temporary index so no file is ever checked out or deleted on disk.
#
#   ./publish.sh                 # rebuild, verify, publish "update cards"
#   ./publish.sh "new repo row"  # publish with a message
set -euo pipefail
cd "$(dirname "$0")"

PUB=main
SRC=$(git rev-parse --abbrev-ref HEAD)
PY=.venv/bin/python
IDX=.git/publish-index
MSG=${1:-update cards}

[ -x "$PY" ] || PY=python3

echo "== build + verify on $SRC"
"$PY" build.py
"$PY" extra_cards.py
"$PY" verify.py

# Cache busting: github serves the card through a CDN keyed by URL, so a changed
# SVG under an unchanged URL is stale for minutes (measured: 2 of them). Every
# image URL carries ?v=<content hash>, re-stamped on each publish.
echo "== stamp cache-busting hashes"
STAMPED=$(mktemp .git/stamped.XXXXXX)
"$PY" - "$STAMPED" <<'PYEOF'
import hashlib, pathlib, sys
root = pathlib.Path(".")
txt = (root / "README.md").read_text()
for name in ("banner", "unibus", "rack", "boot"):
    h = hashlib.sha256((root / "assets" / f"{name}.svg").read_bytes()).hexdigest()[:12]
    txt = txt.replace(f"@hash:{name}@", h)
if "@hash:" in txt:
    sys.exit("unresolved @hash: placeholder left in README.md")
pathlib.Path(sys.argv[1]).write_text(txt)
PYEOF
BLOB=$(git hash-object -w "$STAMPED")
rm -f "$STAMPED"

echo "== assemble $PUB"
rm -f "$IDX"
GIT_INDEX_FILE=$IDX git read-tree "$SRC"
GIT_INDEX_FILE=$IDX git ls-files -z | while IFS= read -r -d '' f; do
  case "$f" in
    README.md|.gitignore|assets/*) : ;;              # published
    *) GIT_INDEX_FILE=$IDX git rm --cached -q -- "$f" ;;
  esac
done
GIT_INDEX_FILE=$IDX git update-index --add --cacheinfo 100644,"$BLOB",README.md
TREE=$(GIT_INDEX_FILE=$IDX git write-tree)
rm -f "$IDX"

PARENT=()
git rev-parse --verify --quiet "refs/heads/$PUB" >/dev/null && PARENT=(-p "refs/heads/$PUB")
COMMIT=$(git commit-tree "$TREE" "${PARENT[@]}" -m "profile: $MSG")
git branch -f "$PUB" "$COMMIT"

echo "== $PUB tree"
git ls-tree -r --name-only "$PUB"
echo "== image urls as published"
git show "$PUB:README.md" | grep -o 'assets/[a-z]*\.svg?v=[a-f0-9]*'

if git ls-remote --exit-code --heads origin "$PUB" >/dev/null 2>&1; then
  git push origin "$PUB" --force-with-lease
else
  git push -u origin "$PUB"
fi
echo "== done: $(git rev-parse --short "$PUB")"
