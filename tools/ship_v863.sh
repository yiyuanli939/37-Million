#!/bin/sh
# tools/ship_v863.sh "提交说明" V0866 ...：合稿、核对、试排、提交、合并、排队、推送
set -e
msg="$1"; shift
T='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvqfivPkx2a9TQfxAAu'
python3 tools/assemble_v863.py "$@" >/dev/null
python3 tools/fin_v863.py "$@"
for v in "$@"; do
  for w in $(grep "^$v," volumes.csv | cut -d, -f5 | tr ';' '\n' | cut -d@ -f1); do python3 tools/check.py texts/*/*/$w.zh.md | grep -v '^警告' | grep -v ' 0 个未通过' || true; done
  python3 tools/build_volume.py $v | tail -1
done
git add texts glossary release-notes tools
git commit -qm "$msg$T" || true
git fetch -q origin main
git merge --no-edit -q origin/main >/dev/null 2>&1 || sh tools/merge_v863.sh
for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$T"
git push -q
git status --short | head -5
