#!/usr/bin/env python3
"""按首尾词语生成希腊原文切除区间。输入 TSV（wid 单元 首部 尾部）追加到 tools/cuts-V0691-V0701.json。"""
import json, sys, unicodedata as ud
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import parse_greek

F = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent / "cuts-V0691-V0701.json"
old = json.loads(F.read_text(encoding="utf-8")) if F.exists() else []
cache = {}
for line in open(sys.argv[1], encoding="utf-8"):
    wid, seq, a, b = line.rstrip("\n").split("\t")
    u = cache.setdefault(wid, parse_greek.load(wid).units)[int(seq) - 1]
    n = lambda s: ud.normalize("NFC", s).replace("’", "'").replace("᾽", "'")
    t = n(u.text)
    assert len(t) == len(u.text), (wid, seq, "归一化改变长度")
    i = t.find(n(a))
    j = t.find(n(b), i) if i >= 0 else -1
    if i < 0 or j < 0:
        print("未找到", wid, seq, a if i < 0 else b, "||", u.text)
        continue
    row = [wid, int(seq), i, j + len(n(b))]
    if row not in old:
        old.append(row)
    print(wid, seq, "切除：", u.text[row[2]:row[3]])
F.write_text(json.dumps(sorted(old), ensure_ascii=False) + "\n", encoding="utf-8")
