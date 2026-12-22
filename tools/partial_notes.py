#!/usr/bin/env python3
"""为各卷写 release-notes/Vxxxx.md：列出单元内部分语句从略处（整单元从略由 build 自动列出）。"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import zh
from common import MANIFEST, VOLUMES, read_csv, parse_parts, zh_path
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
for v in sys.argv[1:]:
    lines = []
    for wid, lo, hi in parse_parts(vols[v]["parts"]):
        meta, units = zh.load(zh_path(man[wid]["period"], man[wid]["author_slug"], wid))
        part = [a for a, b, t in units if "〔从略〕" in t and lo <= a <= hi]
        pend = [a for a, b, t in units if "〔暂缺译文〕" in t and lo <= a <= hi]
        if part:
            lines.append(f"- {meta['title_zh']}（{wid}）单元内部分语句从略：" + "、".join(f"@{a}" for a in part))
        if pend:
            lines.append(f"- {meta['title_zh']}（{wid}）暂缺译文：" + "、".join(f"@{a}" for a in pend))
    if lines:
        (ROOT / "release-notes" / f"{v}.md").write_text(
            "**未翻译部分**：以下单元中涉及未成年人、亲属之间或强迫等情形的性内容语句未翻译，希腊原文一并切除，书中原位置注明。\n\n"
            + "\n".join(lines) + "\n", encoding="utf-8")
    print(v, len(lines))
