#!/usr/bin/env python3
"""由审校记下的 .work/cuts/*.jsonl 生成 tools/cuts-V0634-V0648.json，并列出尚无切割位置的从略单元。"""
import glob, json, sys, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import parse_greek, zh
out_p = ROOT / "tools/cuts-V0634-V0648.json"
spans = {tuple(x) for x in json.loads(out_p.read_text())} if out_p.exists() else set()
cache, bad = {}, []
def units(w):
    if w not in cache:
        cache[w] = {u.seq: u.text for u in parse_greek.load(w).units}
    return cache[w]
for f in glob.glob(str(ROOT / ".work/cuts/*.jsonl")):
    for line in open(f, encoding="utf-8"):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            t = units(r["wid"])[int(r["unit"])]
            i = t.index(r["from"])
            j = t.index(r["to"], i) + len(r["to"])
            spans.add((r["wid"], int(r["unit"]), i, j))
        except Exception as e:
            bad.append((Path(f).name, line[:60], type(e).__name__))
merged = []
for w, u, i, j in sorted(spans):
    if merged and merged[-1][:2] == [w, u] and i <= merged[-1][3]:
        merged[-1][3] = max(j, merged[-1][3])
    else:
        merged.append([w, u, i, j])
out_p.write_text(json.dumps(merged, ensure_ascii=False))
print("切口", len(merged), "无法定位", len(bad))
for b in bad:
    print(" ", b[0], b[1][:40], b[2])
have = {(w, u) for w, u, _, _ in merged}
for f in glob.glob(str(ROOT / "texts/5-late-antique/*/*.zh.md")):
    w = Path(f).name[:-6]
    if w[:3] not in ("tro", "vrw", "vmw", "vky", "vta"):
        continue
    for a, b, t in zh.load(Path(f))[1]:
        if "〔从略〕" in t and (w, a) not in have:
            print("缺切口", w, a)
