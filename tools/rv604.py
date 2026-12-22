#!/usr/bin/env python3
"""V0604–V0618 审校切段与并回。 rv604.py split V0604 … | merge V0604 …"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh, parse_greek
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts, zh_path

man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
RV = ROOT / ".work" / "rv"

def path(wid):
    r = man[wid]
    return zh_path(r["period"], r["author_slug"], wid)

def split(vid, limit=11000):
    jobs, cur, w = [], [], 0
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        src = parse_greek.load(wid).units
        _, units = zh.load(path(wid))
        us = [u for u in units if u[0] >= lo and u[1] <= hi]
        assert us and us[0][0] == lo and us[-1][1] == hi, (vid, wid, lo, hi)
        seg = []
        for u in us:
            if "暂缺译文" in u[2]:
                if seg:
                    cur.append((wid, seg)); seg = []
                continue
            seg.append(u)
            w += sum(x.words for x in src[u[0] - 1:u[1]])
            if w >= limit:
                cur.append((wid, seg)); jobs.append(cur); cur, seg, w = [], [], 0
        if seg:
            cur.append((wid, seg))
    if cur:
        if jobs and w < limit * 0.25:
            jobs[-1] += cur
        else:
            jobs.append(cur)
    for i, j in enumerate(jobs, 1):
        d = RV / f"{vid}-{i:02d}"
        d.mkdir(parents=True, exist_ok=True)
        lines = []
        for wid, seg in j:
            f = d / f"{wid}_{seg[0][0]}-{seg[-1][1]}.zh.md"
            f.write_text("".join(f"### @{a}" + (f"-{b}" if b != a else "") + f"\n{t.strip()}\n\n" for a, b, t in seg), encoding="utf-8")
            lines.append(f"- `{wid}` @{seg[0][0]}-{seg[-1][1]}：译文 `{f}`")
        (d / "job.md").write_text("\n".join(lines) + f"\n\n审校记录写到 `{d}/notes.json`。\n", encoding="utf-8")
    print(vid, len(jobs))

def merge(vid):
    cutsf = ROOT / "tools/cuts-V0604-V0618.json"
    cuts = json.loads(cutsf.read_text())
    bad = []
    for d in sorted(RV.glob(f"{vid}-*")):
        nf = d / "notes.json"
        if not nf.exists() or (d / "merged").exists():
            if not nf.exists(): bad.append(f"{d.name} 无审校记录")
            continue
        notes = json.loads(nf.read_text(encoding="utf-8"))
        for f in sorted(d.glob("*.zh.md")):
            wid = f.name.split("_")[0]
            meta, units = zh.load(path(wid))
            new = zh.parse(f.read_text(encoding="utf-8"))[1]
            lo, hi = map(int, f.name.split("_")[1][:-6].split("-"))
            if not new or new[0][0] != lo or new[-1][1] != hi or any(y[0] != x[1] + 1 for x, y in zip(new, new[1:])):
                bad.append(f"{d.name} {f.name} 对齐错误"); continue
            units = sorted([u for u in units if u[1] < lo or u[0] > hi] + new)
            path(wid).write_text(zh.render(meta, units), encoding="utf-8")
            rv = path(wid).with_name(f"{wid}.review.md")
            txt = rv.read_text(encoding="utf-8") if rv.exists() else f"# 审校记录（{wid}）\n"
            ch = [x for x in notes.get("changes", []) if x.get("wid", wid) == wid and lo <= int(x.get("unit", lo)) <= hi]
            txt += f"\n## @{lo}–{hi}（独立审校）\n" + ("".join(f"- @{x.get('unit')}：{x.get('note')}\n" for x in ch) or "本段无改动\n")
            rv.write_text(txt, encoding="utf-8")
        for c in notes.get("cuts", []):
            t = parse_greek.load(c["wid"]).units[int(c["unit"]) - 1].text
            i = t.find(c["from"]); j = t.find(c["to"], i) if i >= 0 else -1
            if j < 0:
                bad.append(f"切割未匹配 {c}"); continue
            x = [c["wid"], int(c["unit"]), i, j + len(c["to"])]
            if not any(y[:2] == x[:2] and y[2] < x[3] and x[2] < y[3] for y in cuts):
                cuts.append(x)
        (d / "merged").touch()
    cutsf.write_text(json.dumps(cuts, ensure_ascii=False))
    print(vid, "并回；问题：", bad or "无")

if __name__ == "__main__":
    for v in sys.argv[2:]:
        {"split": split, "merge": merge}[sys.argv[1]](v)
