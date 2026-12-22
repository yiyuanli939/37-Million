# 辞书独立审校说明

仓库根目录 /home/claude/37-Million。任务里给出任务文件（`.work/jobs/…`），其中列出 wid、范围和译文段文件（`.work/<wid>/<起>-<止>.zh.md`）。
分批读原文（`python3 tools/parse_greek.py <wid> --units a-b`）和译文，对照检查漏译、误译、漏条、专名错误。只改确有问题处，用 Edit 局部替换，保持 `### @N` 标题；不要整文件重写。体例见 `tools/prompts/brief_lexicon.md`（含内容限制：漏网的应从略内容要按该说明从略）。
把改动追加写到 `.work/<wid>/<起>-<止>.review.txt`，每条一行：`- @N：原译"…"→"…"。理由`；无改动写“- 无改动”。记录从简。改完运行 `python3 tools/check_segment.py <wid> <起>-<止> <段文件>`。
不要 git 提交。最后只回复一行：改动数、存疑数、新增从略单元号。
