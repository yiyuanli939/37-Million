#!/bin/sh
# tools/pub_v878.sh V0878 ...：提交、合并 main、排入发布队列、推送（即触发发布）
set -e
trailer='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvqGxCs6UNxicvZz2BP'
git add texts glossary release-notes tools
git commit -qm "译审：$*$trailer" || true
git fetch -q origin main
if ! git merge --no-edit -q origin/main; then
  python3 tools/union_merge.py
  if [ -n "$(git diff --name-only --diff-filter=U)" ]; then echo "合并冲突"; git diff --name-only --diff-filter=U; exit 1; fi
  git commit -qm "合并 main$trailer"
fi
for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$trailer"
git push -q -u origin claude/project-thread-8i20zl
git status -sb | head -2
