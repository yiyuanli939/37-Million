#!/bin/bash
# tools/pub908.sh <卷> <提交说明>：提交当前内容、合并 main、排入发布队列、推送
set -e
vol=$1; cd "$(dirname "$0")/.."
T='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvrbedZK1wsGcqjwMqK'
git add texts glossary release-notes tools progress; git commit -qm "$2$T"
git fetch -q origin main
if ! git merge -q --no-edit origin/main >/dev/null 2>&1; then
  files=$(git diff --name-only --diff-filter=U)
  for f in $files; do case $f in releases.txt|glossary/*.tsv) ;; *) echo "需手工解决: $f"; exit 1;; esac; done
  python3 tools/resolve_union.py $files; git commit -qm "合并 main$T"
fi
grep -qx $vol releases.txt || echo $vol >> releases.txt
test $(wc -l < releases.txt) -gt 1000
git add releases.txt; git commit -qm "$vol 排入发布队列$T"; git push -q; echo "$vol 已推送"
