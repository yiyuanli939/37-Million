#!/usr/bin/env python3
"""扩充卷组装：同 assemble_vol.py，但作者中文名按作品号给出。用法：tools/assemble_ogc.py 名单.json <卷>...
名单.json: {"wid": ["作者中文名", "作品中文题名(可空，空则取 meta)"]}"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, VOLUMES, read_csv, parse_parts
names = json.load(open(sys.argv[1], encoding="utf-8"))
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
done = set()
for vid in sys.argv[2:]:
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        d = ROOT / ".work" / wid
        if wid in done or not list(d.glob("*.zh.md")):
            continue
        done.add(wid)
        title = names[wid][1]
        for m in sorted(d.glob("*.meta.json"), key=lambda p: int(p.name.split("-")[0])):
            try:
                title = title or json.loads(m.read_text(encoding="utf-8")).get("title_zh", "")
            except json.JSONDecodeError:
                print("坏 meta", m)
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", title, "--author-zh", names[wid][0]]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True, stdout=subprocess.DEVNULL)
        print(wid, title)
