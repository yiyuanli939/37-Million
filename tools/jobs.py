#!/usr/bin/env python3
"""把一卷切成若干翻译任务文件 .work/jobs/<卷>-NN.md（每个约 --words 词；小作品合并）。"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts
import segments

ap = argparse.ArgumentParser()
ap.add_argument("vid"); ap.add_argument("--words", type=int, default=5000)
a = ap.parse_args()
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
parts = parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[a.vid]["parts"])
jobs, cur, w = [], [], 0
for wid, lo, hi in parts:
    for s, e, n in segments.cut(wid, lo, hi, a.words):
        if cur and w + n > a.words * 1.3:
            jobs.append(cur); cur, w = [], 0
        cur.append((wid, s, e, n)); w += n
        if w >= a.words:
            jobs.append(cur); cur, w = [], 0
if cur:
    jobs.append(cur)
d = ROOT / ".work" / "jobs"; d.mkdir(parents=True, exist_ok=True)
for i, j in enumerate(jobs, 1):
    lines = []
    for wid, s, e, n in j:
        r = man[wid]
        out = ROOT / ".work" / wid
        out.mkdir(parents=True, exist_ok=True)
        lines.append(f"- `{wid}` @{s}-{e}（约 {n} 词；{r['author_en']}《{r['work_en']}》；{r['format']}）"
                     f"  → `{out}/{s}-{e}.zh.md`、`{out}/{s}-{e}.meta.json`")
    p = d / f"{a.vid}-{i:02d}.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(p.name, sum(x[3] for x in j), " ".join(f"{x[0]}@{x[1]}-{x[2]}" for x in j))
