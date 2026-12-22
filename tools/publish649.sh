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
git merge --no-edit -q origin/main || { echo "合并冲突，需手工处理"; exit 1; }
for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$trailer"
git push -q -u origin claude/project-thread-1x61p6
