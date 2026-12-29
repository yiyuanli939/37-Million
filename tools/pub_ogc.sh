#!/bin/sh
# tools/pub_ogc.sh "提交说明"：提交、合并 main、推送当前分支（发布队列已改好时即触发发布）
set -e
git add texts glossary release-notes tools releases.txt
git commit -qm "$1

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Cbntvp8fMv8fX3q4CSpnEY"
git fetch -q origin main
git merge --no-edit -q origin/main || { echo "合并冲突"; git diff --name-only --diff-filter=U; exit 1; }
git push -q
git status -sb | head -3
