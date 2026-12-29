#!/usr/bin/env python3
"""按首尾词语生成扩充卷的希腊原文切除区间，写入 tools/cuts-ogc-V0788.json。
输入 JSONL：{"wid","unit","from","to"}；from 为空串指单元开头，to 为空串指单元末尾。"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import parse_greek
F = Path(__file__).parent / "cuts-ogc-V0788.json"
rows = json.loads(F.read_text(encoding="utf-8")) if F.exists() else []
cache = {}
for line in open(sys.argv[1], encoding="utf-8"):
    if not line.strip():
        continue
    c = json.loads(line)
    t = cache.setdefault(c["wid"], parse_greek.load(c["wid"]).units)[c["unit"] - 1].text
    i = t.index(c["from"]) if c["from"] else 0
    j = t.index(c["to"], i) + len(c["to"]) if c["to"] else len(t)
    row = [c["wid"], c["unit"], i, j]
    if row not in rows:
        rows.append(row)
    print(c["wid"], c["unit"], "切除：", t[i:j][:50], "…", t[i:j][-30:])
F.write_text(json.dumps(sorted(rows), ensure_ascii=False) + "\n", encoding="utf-8")
