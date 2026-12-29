#!/usr/bin/env python3
"""V0968–V0982 任务文件。tools/jobs_v968.py t  → .work/j968/V0968-t01.txt …
tools/jobs_v968.py r V0968  → 该卷的审校任务文件。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import segments, parse_greek
from common import ROOT, VOLUMES, read_csv, parse_parts
J = ROOT / ".work" / "j968"; J.mkdir(parents=True, exist_ok=True)
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
ALL = [f"V0{n}" for n in range(968, 983)]

def items(vid):
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        (ROOT / ".work" / wid).mkdir(parents=True, exist_ok=True)
        for s, e, w in segments.cut(wid, lo, hi, 4500):
            yield wid, s, e, w

def pack(vid, kind, size, brief):
    jobs, cur, n = [], [], 0
    for wid, s, e, w in items(vid):
        if cur and n + w > size * 1.2:
            jobs.append((cur, n)); cur, n = [], 0
        cur.append(f"- {wid} @{s}-{e}（约{w}词） → {ROOT}/.work/{wid}/{s}-{e}.zh.md"); n += w
    if cur: jobs.append((cur, n))
    for i, (c, n) in enumerate(jobs, 1):
        (J / f"{vid}-{kind}{i:02d}.txt").write_text(f"先读 {ROOT}/tools/prompts/{brief}，再逐项完成：\n" + "\n".join(c) + "\n", encoding="utf-8")
    print(vid, kind, len(jobs), [n for _, n in jobs])

if sys.argv[1] == "t":
    for v in (sys.argv[2:] or ALL): pack(v, "t", 4500, "brief_v968.md")
else:
    for v in sys.argv[2:]: pack(v, "r", 9000, "brief_review_v968.md")
