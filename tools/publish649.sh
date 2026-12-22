#!/bin/sh
# tools/publish649.sh "提交说明" V0649 ...：提交、合并 main、排入发布队列并推送
set -e
msg="$1"; shift
trailer='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvpHEYHwnZ8kLtV21Wh'
git add texts glossary release-notes tools
git commit -qm "$msg$trailer"
git fetch -q origin main
if ! git merge --no-edit -q origin/main; then
  git show MERGE_HEAD:releases.txt > releases.txt
  git diff --name-only --diff-filter=U | grep -q names.tsv && python3 tools/union649.py
  git add releases.txt glossary/names.tsv
  [ -z "$(git diff --name-only --diff-filter=U)" ] || { echo "合并冲突，需手工处理"; exit 1; }
  git commit -qm "合并 main$trailer"
fi
for v in V0649 V0657 V0660 V0662 V0650 V0651 V0658 V0659 "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$trailer"
git push -q -u origin claude/project-thread-1x61p6
