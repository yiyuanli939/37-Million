#!/bin/sh
# 把未组装的译稿存进仓库，防止中断丢失
cd "$(dirname "$0")/.." && d=progress/wip-V0634-V0648 && mkdir -p $d && (cd .work && cp -r --parents */*.zh.md */*.meta.json ../$d/) && git add $d tools && git commit -qm "存档：V0634–V0648 初译草稿

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvtMXsAYz3bnxAAPH2H" && git push -qu origin claude/project-thread-kjujh5
