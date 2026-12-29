#!/usr/bin/env python3
"""汇总 .work 里的切除清单：*.cuts.json → tools/cuts-V0878-V0892.json（性内容从略），
*.nongreek.json → tools/nongreek-V0878-V0892.json（底本混入的非希腊文）。
非希腊文区间里希腊字母过多的拒收并列出。可重复运行（与已有清单取并集）。"""
import json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import parse_greek
from common import ROOT
G = re.compile(r"[Ͱ-Ͽἀ-῿]")
cache = {}
def text(w, u):
    cache.setdefault(w, parse_greek.load(w).units)
    return cache[w][u - 1].text
for kind, out in (("cuts", "cuts-V0878-V0892.json"), ("nongreek", "nongreek-V0878-V0892.json")):
    f = ROOT / "tools" / out
    rows = [tuple(r) for r in json.loads(f.read_text(encoding="utf-8"))] if f.exists() else []
    for s in sorted((ROOT / ".work").glob(f"ogc*/*.{kind}.json")):
        for w, u, i, j in json.loads(s.read_text(encoding="utf-8")):
            t = text(w, u)[i:j]
            letters = sum(c.isalpha() for c in t)
            if kind == "nongreek" and len(G.findall(t)) > max(2, letters * 0.15):
                print("拒收（含希腊文）", w, u, i, j, t[:80].replace("\n", " "))
                continue
            rows.append((w, u, i, j))
    merged = []
    for w, u, i, j in sorted(set(rows)):
        if merged and merged[-1][:2] == [w, u] and i <= merged[-1][3]:
            merged[-1][3] = max(j, merged[-1][3])
        else:
            merged.append([w, u, i, j])
    f.write_text(json.dumps(merged, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, len(merged))
