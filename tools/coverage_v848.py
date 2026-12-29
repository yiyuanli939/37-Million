#!/usr/bin/env python3
"""逐任务核对翻译段覆盖与检查结果：tools/coverage_v848.py V0848 …（--review 另查审校记录）"""
import re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
vols = [a for a in sys.argv[1:] if a[0] == "V"]
for v in vols:
    for job in sorted((ROOT / ".work/jobs").glob(f"{v}-*.md")):
        for wid, s, e in re.findall(r"`(ogc\d+)` @(\d+)-(\d+)", job.read_text(encoding="utf-8")):
            f = ROOT / ".work" / wid / f"{s}-{e}.zh.md"
            if not f.exists():
                print(job.name, wid, s, e, "缺译文"); continue
            r = subprocess.run([sys.executable, str(ROOT / "tools/check_segment.py"), wid, f"{s}-{e}", str(f)], capture_output=True, text=True)
            if r.returncode:
                print(job.name, wid, s, e, (r.stdout + r.stderr).strip()[:300])
            if "--review" in sys.argv and not f.with_name(f"{s}-{e}.review.md").exists():
                print(job.name, wid, s, e, "缺审校")
