#!/usr/bin/env python3
"""打印指定卷（如 V0139 V0140）已有的译文文件路径。"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts, zh_path
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
for v in sys.argv[1:]:
    for wid, _, _ in parse_parts(vols[v]["parts"]):
        p = zh_path(man[wid]["period"], man[wid]["author_slug"], wid)
        if p.exists():
            print(p.relative_to(ROOT))
