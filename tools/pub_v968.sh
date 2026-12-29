#!/bin/sh
# tools/pub_v968.sh V0968：合稿、检查排版、提交、合并 main、排入发布队列、推送
set -e
cd "$(dirname "$0")/.."
T='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvpKRmE8HpU5HziaR1r'
for v in "$@"; do
  python3 tools/assemble_v968.py $v
  python3 tools/build_volume.py $v --out .work/out-$v | tail -3
  git add texts glossary release-notes tools
  git commit -qm "译：扩充卷 $v$T"
done
git fetch -q origin main
if ! git merge -q --no-edit origin/main >/dev/null 2>&1; then
  files=$(git diff --name-only --diff-filter=U)
  for f in $files; do case $f in releases.txt|glossary/*.tsv) ;; *) echo "需手工解决: $f"; exit 1;; esac; done
  python3 tools/resolve_union.py $files
  git commit -qm "合并 main$T"
fi
for v in "$@"; do grep -qx $v releases.txt || echo $v >> releases.txt; done
test $(wc -l < releases.txt) -gt 800
git add releases.txt; git commit -qm "$* 排入发布队列$T"
git push -q origin claude/project-thread-nlnf3b; echo "$* 已推送"
