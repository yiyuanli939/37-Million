#!/bin/sh
# tools/release_v634.sh V0638 …：生成切口与部分从略说明、标已审、合并 main、排发布、推送
set -e
python3 tools/make_cuts_v634.py | grep -v '^缺切口'
python3 tools/titles_v634.py
for v in "$@"; do python3 tools/mark_reviewed.py $v; done
git checkout -q releases.txt
python3 tools/partial_notes.py "$@"
t='

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvtMXsAYz3bnxAAPH2H'
git add texts glossary tools release-notes
git commit -qm "$*：审校完成$t"
git fetch -q origin main
git merge --no-edit -q origin/main || { sh tools/merge_main.sh && git add glossary releases.txt && git commit -q --no-edit; }
for v in "$@"; do grep -qx $v releases.txt || echo $v >> releases.txt; done
git add releases.txt
git commit -qm "$* 排入发布队列$t"
git push -q origin claude/project-thread-kjujh5
