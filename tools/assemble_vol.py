#!/usr/bin/env python3
"""按卷合并译名并组装译文文件；打印缺段。用法：tools/assemble_vol.py <卷> 作者译名.json"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts
authors = json.loads(sys.argv[2])
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
for wid, lo, hi in parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[sys.argv[1]]["parts"]):
    d = ROOT / ".work" / wid
    title = ""
    for m in sorted(d.glob("*.meta.json")):
        try:
            title = title or json.loads(m.read_text(encoding="utf-8")).get("title_zh", "")
        except json.JSONDecodeError:
            print("坏 meta", m)
    if not list(d.glob("*.zh.md")):
        print("缺", wid); continue
    for cmd in (["names", wid], ["assemble", wid, "--title-zh", title or man[wid]["work_en"],
                                  "--author-zh", authors[wid[:3]]]):
        subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True, stdout=subprocess.DEVNULL)
