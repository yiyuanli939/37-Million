#!/usr/bin/env python3
"""V0679–V0690：把 .work 里已审校的段并入译文文件（按单元号取并集，不丢别的线程的单元）。

  tools/assemble_v679.py V0679 [V0687 …]
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts, zh_path
import punct, zh

INFO = {
    "xpw-ad": ("荷马〈伊利亚特〉注", "忒萨洛尼基的欧斯塔提奥斯"),
    "woy-aa": ("书目第212号（埃涅西得摩斯〈皮浪派论说〉）", "佛提乌"),
    "woy-ao": ("词典（上，Α–Δ）", "佛提乌"),
    "woy-an": ("词典（下，Ε–Ω）", "佛提乌"),
    "yem-aa": ("词典", "伪佐纳拉斯"),
}
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
CUTS = ROOT / "tools/cuts-V0679-V0690.json"
cuts = json.loads(CUTS.read_text()) if CUTS.exists() else []
for vid in sys.argv[1:]:
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        d = ROOT / ".work" / wid
        segs = [p for p in d.glob("*.zh.md") if lo <= int(p.name.split("-")[0]) <= hi]
        new, doubts, reviews = [], [], []
        subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), "names", wid], check=True, stdout=subprocess.DEVNULL)
        for p in sorted(segs, key=lambda p: int(p.name.split("-")[0])):
            new += zh.parse(p.read_text(encoding="utf-8"))[1]
            stem = p.name[:-len(".zh.md")]
            if (d / f"{stem}.meta.json").exists():
                try:
                    doubts += [f"- @{x.get('unit')}：{x.get('note')}" for x in
                               json.loads((d / f"{stem}.meta.json").read_text(encoding="utf-8")).get("doubts", [])]
                except (json.JSONDecodeError, AttributeError):
                    print("坏 meta", stem)
            if (d / f"{stem}.cuts.json").exists():
                cuts += [c for c in json.loads((d / f"{stem}.cuts.json").read_text()) if c not in cuts]
            if (d / f"{stem}.review.md").exists():
                reviews.append(f"## @{stem}（审校）\n" + (d / f"{stem}.review.md").read_text(encoding="utf-8").strip())
            else:
                print("未审校", wid, stem)
        r = man[wid]
        path = zh_path(r["period"], r["author_slug"], wid)
        old = zh.load(path)[1] if path.exists() else []
        units = [u for u in old if not any(u[0] <= b and a <= u[1] for a, b, _ in new)]
        units = sorted(units + [(a, b, punct.fix_quotes(t)) for a, b, t in new], key=lambda u: u[0])
        have = {i for a, b, _ in units for i in range(a, b + 1)}
        gap = [i for i in range(lo, hi + 1) if i not in have]
        if gap:
            sys.exit(f"{vid} {wid} 缺单元 {gap[:10]}…共 {len(gap)}")
        title, author = INFO[wid]
        commit = [l.split("=", 1)[1] for l in (ROOT / "source.lock").read_text().splitlines() if l.startswith("commit=")][0][:7]
        meta = {"eul_wid": wid, "title_zh": title, "author_zh": author, "source_commit": commit,
                "status": "reviewed", "translator": "Claude (AI)", "reviewer": "Claude (AI, 独立审校)", "keep_greek": "yes"}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(zh.render(meta, units), encoding="utf-8")
        rv = path.with_name(f"{wid}.review.md")
        if not rv.exists():
            rv.write_text(f"# 审校记录：{author}《{title}》（{wid}）\n\n", encoding="utf-8")
        with open(rv, "a", encoding="utf-8") as f:
            f.write(f"## {vid} 翻译时的存疑\n" + "\n".join(doubts) + "\n\n" + "\n\n".join(reviews) + "\n\n")
        print(vid, wid, len(new), "单元", path.relative_to(ROOT))
CUTS.write_text(json.dumps(cuts, ensure_ascii=False))
