#!/bin/sh
# tools/pub_v938.sh "提交说明" V0938 ...：提交、合并 main、排入发布队列、推送
set -e
msg="$1"; shift
trailer='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Cbntvpsu8Lk6DTkRnqB6r2'
git add texts glossary release-notes tools
git commit -qm "$msg$trailer" || true
git fetch -q origin main
if ! git merge --no-edit -q origin/main; then
  python3 tools/merge_resolve_v818.py && git commit -q --no-edit || { echo "合并冲突，需手工处理"; exit 1; }
fi
if [ $# -gt 0 ]; then
  for v in "$@"; do grep -qx "$v" releases.txt || echo "$v" >> releases.txt; done
  git add releases.txt
  git commit -qm "$* 排入发布队列$trailer"
fi
git push -q origin HEAD:claude/project-thread-ib89k8
