#!/usr/bin/env python3
"""为指定卷生成翻译子任务说明，输出 .work/jobs-<卷>.txt（每行一个任务：若干说明文件）。

  tools/vol_jobs.py V0094 [--seg 4000]
"""
import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import batch
from common import VOLUMES, parse_parts, read_csv

ap = argparse.ArgumentParser()
ap.add_argument("volumes", nargs="+")
ap.add_argument("--seg", type=int, default=4000)
a = ap.parse_args()
vols = {v["volume"]: v for v in read_csv(VOLUMES)}
batch.WORK.mkdir(exist_ok=True)
for vid in a.volumes:
    jobs, cur, w = [], [], 0
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        for s in batch.make_prompts(wid, lo, hi, a.seg):
            if cur and w + s["words"] > a.seg * 1.15:
                jobs.append(cur)
                cur, w = [], 0
            cur.append(s["file"])
            w += s["words"]
    if cur:
        jobs.append(cur)
    (batch.WORK / f"jobs-{vid}.txt").write_text("".join(" ".join(j) + "\n" for j in jobs))
    print(vid, len(jobs))
