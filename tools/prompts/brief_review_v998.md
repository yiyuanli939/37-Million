# V0998–V1008 独立审校说明

仓库根目录 /home/claude/37-Million。你是独立审校。任务文件列出“作品 @单元范围 → 输出路径”。初译就在所列的 `.zh.md` 路径，直接审校并修改这些文件（用 Edit 或 python 局部替换）。
原文：`python3 tools/parse_greek.py <wid> --units <起>-<止>`（分小段读全）。体例与从略规则：`STYLE.md`、`tools/prompts/brief_v818.md`、`tools/prompts/brief_v998.md`。专名查 `glossary/names.tsv`（grep）。

对照原文检查漏译（尤其整句、长单元后半被概述或跳过）、误译、增译、专名不一、从略是否到位（切除区间见同名 `.cuts.json`）。只改确有问题处，保持 `### @N` 标题；漏掉的补译；应从略而未从略的按规则处理，记录里不得复述。
每个译文文件旁写 `<起>-<止>.review.md`：每条一行 `- @12：原译"…"→"…"。理由：…`；无改动写“- 本段无改动”。记录从简。改完运行 `python3 tools/check_segment.py <wid> <起>-<止> <.zh.md>`。不做任何 git 操作。
最后只回复一行：改动数、存疑数、新增从略单元号（如有）。
