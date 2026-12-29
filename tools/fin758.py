#!/usr/bin/env python3
"""V0758–V0772 线程：tools/fin758.py asm V0758（合并译名、组装）｜done V0758（标审校、核对）。"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path

AUTHORS = {"ogc001229": ("埃皮法尼乌斯", "驳异端大全（药箱）"), "ogc001338": ("埃瓦格里乌斯", "教会史"),
           "ogc002394": ("费拉德尔菲亚的马尔科斯", "残篇"), "ogc002407": ("执事马可", "加沙主教波菲利行传"),
           "ogc002454": ("墨托狄奥斯", "论殉道者（残篇）"), "ogc002455": ("墨托狄奥斯", "《约伯记》残篇（经文链）"),
           "ogc002456": ("墨托狄奥斯", "归属不明残篇（伪）"), "ogc002797": ("菲洛斯托尔吉奥斯", "教会史（佛提乌节录）"),
           "ogc003130": ("索佐梅诺斯", "教会史"), "ogc003439": ("狄奥多勒", "教会史"),
           "ogc003440": ("狄奥多勒", "修道士传（爱神者史）"), "ogc000868": ("君士坦丁七世", "论帝国行政"),
           "ogc000869": ("君士坦丁七世", "礼仪书（第1卷第1–92章）"), "ogc000870": ("君士坦丁七世", "论军区"),
           "ogc001538": ("格奥尔吉奥斯·阿克罗波利特斯", "编年史"), "ogc001539": ("格奥尔吉奥斯·阿克罗波利特斯", "驳拉丁人"),
           "ogc001543": ("格奥尔吉奥斯·帕希梅雷斯", "米海尔·帕列奥列格纪事（六卷）"),
           "ogc002127": ("约翰·斯基利齐斯", "历史概要"), "ogc002144": ("拉奥尼科斯·哈尔科孔狄利斯", "历史"),
           "ogc002148": ("助祭利奥", "历史"), "ogc002465": ("米海尔·阿塔利亚特斯", "历史")}
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}

mode = sys.argv[1]
for vid in sys.argv[2:]:
    om = []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        r = man[wid]
        p = zh_path(r["period"], r["author_slug"], wid)
        if mode == "asm":
            a, t = AUTHORS[wid]
            for c in (["names", wid], ["assemble", wid, "--title-zh", t, "--author-zh", a]):
                subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *c], check=True)
        meta, units = zh.load(p)
        inr = [(a, b, t) for a, b, t in units if b >= lo and a <= hi]
        have = {n for a, b, _ in inr for n in range(a, b + 1)}
        miss = [n for n in range(lo, hi + 1) if n not in have]
        assert not miss, (wid, "缺单元", miss[:10])
        if mode == "done":
            om += [f"{wid} @{a}" for a, b, t in inr if "从略" in t]
            meta["status"], meta["reviewer"] = "reviewed", "Claude (AI, 独立审校)"
            p.write_text(zh.render(meta, units), encoding="utf-8")
        print(p)
    if mode == "done":
        print(vid, "从略", om)
