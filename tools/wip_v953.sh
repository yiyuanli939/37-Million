#!/bin/sh
# 把未组装的译文段备份进 git（断点续作用）
cd /home/claude/37-Million && mkdir -p progress/wip-V0953 && for w in ogc003448 ogc002523 ogc002116 ogc003369 ogc001541 ogc003634 ogc001542 ogc002099 ogc002100 ogc002101 ogc002102; do [ -d .work/$w ] && mkdir -p progress/wip-V0953/$w && cp .work/$w/* progress/wip-V0953/$w/; done; git add progress/wip-V0953 tools/wip_v953.sh; git commit -qm "V0953–V0967 初译段备份

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvpY3HU57YkcyfwoBPm"; git push -q
