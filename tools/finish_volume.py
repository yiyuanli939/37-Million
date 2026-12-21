#!/usr/bin/env python3
"""审校并回后收尾：标记已审校、生成从略清单（release-notes/Vxxxx.md）。

  tools/finish_volume.py V0170 V0171
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_volume as b
import zh
from common import MANIFEST, VOLUMES, parse_parts, read_csv, zh_path

man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
for vid in sys.argv[1:]:
    lines, total = [], 0
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        r = man[wid]
        meta, units = zh.load(zh_path(r["period"], r["author_slug"], wid))
        om = [(x, y) for x, y, t in units if t.strip() == b.OMITTED and y >= lo and x <= hi]
        if om:
            total += len(om)
            lines.append(f"- {meta['author_zh']}《{meta['title_zh']}》（{wid}）"
                         + "、".join(f"@{x}" if x == y else f"@{x}–{y}" for x, y in om))
    note = Path("release-notes") / f"{vid}.md"
    if lines:
        note.write_text("**未翻译部分**：本卷中涉及对未成年人性描写的内容未翻译、不收入（原文与译文均从缺），"
                        "书中原位置注明。按对齐单元整段从略，同一单元内的少量其他注文也随之从缺。"
                        f"共 {total} 个单元：\n\n" + "\n".join(lines) + "\n", encoding="utf-8")
    print(vid, total)
