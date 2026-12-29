#!/usr/bin/env python3
"""V0923–V0937：按卷合并译名、组装译文、汇总切除表。用法：tools/assemble_v923.py V0923 ..."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, VOLUMES, read_csv, parse_parts
titles = dict(l.split("\t") for l in (ROOT / "tools/titles-V0923-V0937.tsv").read_text(encoding="utf-8").split("\n") if l)
cutf = ROOT / "tools/cuts-V0923-V0937.json"
cuts = {tuple(c) for c in json.loads(cutf.read_text())} if cutf.exists() else set()
for vid in sys.argv[1:]:
    for wid, lo, hi in parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[vid]["parts"]):
        if list((ROOT / ".work" / wid).glob("*.zh.md")):   # 本机有分段稿时，切除表以分段稿旁的 cuts 为准
            cuts = {c for c in cuts if not (c[0] == wid and lo <= c[1] <= hi)}
        for f in (ROOT / ".work" / wid).glob("*.cuts.json"):
            a, b = map(int, f.name.split(".")[0].split("-"))
            if lo <= a <= hi:
                cuts |= {tuple(c) for c in json.loads(f.read_text(encoding="utf-8"))}
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", titles[wid], "--author-zh", "金口约翰"]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True)
cutf.write_text(json.dumps(sorted(cuts), ensure_ascii=False) + "\n", encoding="utf-8")
