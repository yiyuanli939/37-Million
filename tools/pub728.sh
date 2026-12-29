#!/bin/bash
# tools/pub728.sh <卷> <wid> <题名> <范围说明>：合稿、切原文、检查排版、合并 main、排入发布队列、推送
set -e
vol=$1; wid=$2; title=$3; range=$4
cd "$(dirname "$0")/.."
T='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvsyM8HUh2qKeEadC4o'
python3 tools/batch.py names $wid
python3 tools/batch.py assemble $wid --title-zh "$title" --author-zh "${AUTHOR:-亚历山大里亚的西里尔}" --status reviewed
p=$(dirname $(ls texts/*/*/$wid.zh.md))/$wid
for f in $(ls .work/$wid/*.review.md 2>/dev/null | sort -V); do echo; cat $f; done >> $p.review.md
python3 tools/check.py $p.zh.md | tail -3
python3 tools/mk_cuts_meta.py $wid
python3 tools/build_volume.py $vol --out /tmp/out-$vol | tail -3
mkdir -p .work/done/$wid; mv .work/$wid/*.{zh.md,meta.json,review.md} .work/done/$wid/ 2>/dev/null || true
git rm -rqf --ignore-unmatch progress/wip-$vol; rm -rf progress/wip-$vol
git add texts release-notes tools glossary progress
git commit -qm "译：《$title》$range（$vol）$T"
git fetch -q origin main
if ! git merge -q --no-edit origin/main >/dev/null 2>&1; then
  files=$(git diff --name-only --diff-filter=U)
  for f in $files; do case $f in releases.txt|glossary/*.tsv) ;; *) echo "需手工解决: $f"; exit 1;; esac; done
  python3 tools/resolve_union.py $files
  git commit -qm "合并 main$T"
fi
grep -qx $vol releases.txt || echo $vol >> releases.txt
test $(wc -l < releases.txt) -gt 800
git add releases.txt; git commit -qm "$vol 排入发布队列$T"
git push -q; echo "$vol 已推送"
