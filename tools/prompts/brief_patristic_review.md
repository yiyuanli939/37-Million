# 独立审校任务说明（V0743–V0757）

按 `tools/prompts/brief_review.md` 做，另按 `tools/prompts/brief_patristic.md` 的体例与从略规则。
审校对象是任务文件中各项对应的译文段文件 `.work/<wid>/<起>-<止>.zh.md`（不是 texts/ 下的文件）。
原文分小段读全；重点查漏段、整句跳过、后半单元被概述、误译、漏网的应从略内容。只用 Edit 做局部替换。
改动记录写到同目录 `<起>-<止>.review.md`（首行 `## @起–止（审校）`，每条一行；无改动写“- 本段无改动”）。
改完运行 `python3 tools/check_segment.py <wid> <起>-<止> <段文件>`。不要做 git 操作。
最后只回复一行：改动数、存疑数、新增从略单元号。
