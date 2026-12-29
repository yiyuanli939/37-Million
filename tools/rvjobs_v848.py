#!/usr/bin/env python3
"""把翻译任务两两合并成审校任务 .work/rvjobs/<卷>-NN.md。"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
d = ROOT / ".work/rvjobs"; d.mkdir(parents=True, exist_ok=True)
for v in sys.argv[1:]:
    jobs = sorted((ROOT / ".work/jobs").glob(f"{v}-*.md"))
    for i in range(0, len(jobs), 2):
        p = d / f"{v}-{i//2+1:02d}.md"
        p.write_text("".join(j.read_text(encoding="utf-8") for j in jobs[i:i+2]), encoding="utf-8")
        print(p.name, end=" ")
    print()
