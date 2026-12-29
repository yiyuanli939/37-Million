#!/bin/sh
# tools/publish_v983.sh "提交说明" V0983 ...：提交、合并 main、排入发布队列、推送
set -e
msg="$1"; shift
trailer='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvqK6SGXFktzGe5g85i'
git add texts glossary release-notes tools
git commit -qm "$msg$trailer" || true
git fetch -q origin main
if ! git merge --no-edit -q origin/main; then
  sh tools/merge_main.sh; git add glossary/names.tsv releases.txt
  [ -z "$(git ls-files -u)" ] || { git ls-files -u; exit 1; }
  git commit -qm "合并 origin/main$trailer"
fi
for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$trailer"
git push -q origin claude/project-thread-2r76es
