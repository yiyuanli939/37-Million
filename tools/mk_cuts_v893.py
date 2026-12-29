#!/usr/bin/env python3
"""按 .work/<wid>/*.meta.json 的 cuts（首尾词语）生成原文切除区间，追加到 tools/cuts-ogc-V0893.json。
用法：tools/mk_cuts_meta.py <wid> …"""
import json, re, sys, unicodedata as ud
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import parse_greek

ROOT = Path(__file__).parent.parent
F = Path(__file__).parent / "cuts-ogc-V0893.json"
old = json.loads(F.read_text(encoding="utf-8")) if F.exists() else []
n = lambda s: ud.normalize("NFC", s).replace("’", "'").replace("᾽", "'")
bad = 0
for wid in sys.argv[1:]:
    units = parse_greek.load(wid).units
    for m in sorted((ROOT / ".work" / wid).glob("*.meta.json")):
        for c in json.loads(m.read_text(encoding="utf-8")).get("cuts", []):
            u = units[int(c["unit"]) - 1]
            t = n(u.text)
            assert len(t) == len(u.text), (wid, u.seq, "归一化改变长度")
            i = t.find(n(c["from"])) if c["from"] else 0
            j = (t.find(n(c["to"]), i) if c["to"] else len(t)) if i >= 0 else -1
            if i < 0 or j < 0:
                print("未找到", m.name, u.seq, c); bad += 1; continue
            row = [wid, u.seq, i, j + len(n(c["to"]))]
            if row not in old:
                old.append(row)
            print(wid, u.seq, "切除", row[3] - row[2], "字符")
F.write_text(json.dumps(sorted(old), ensure_ascii=False) + "\n", encoding="utf-8")
sys.exit(1 if bad else 0)
