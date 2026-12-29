#!/usr/bin/env python3
"""V0649–V0663 线程：合稿（只取已审校段）、生成原文切除表与发布说明。用法：tools/finish649.py V0649 ..."""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import parse_greek, zh, omissions
from common import MANIFEST, VOLUMES, ROOT, parse_parts, read_csv, zh_path

AUTHORS = {"vta": "荷马古注", "uku": "修昔底德古注", "tii": "欧几里得古注", "tom": "奥庇安《渔猎诗》注家",
           "vrc": "阿里斯泰涅托斯", "sji": "伪依纳爵", "tis": "库济科斯的狄奥多尔", "yew": "门徒小歌",
           "yfq": "尤利乌斯·庞波尼乌斯·莱图斯", "vzo": "认信者马克西穆斯", "xwk": "索福尼亚斯",
           "qww": "伪马可·奥勒留", "xpw": "帖撒罗尼迦的欧斯塔修斯"}
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
CUTS = ROOT / "tools" / "cuts-V0649-V0663.json"

def run(*a):
    subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *a], check=True, stdout=subprocess.DEVNULL)

for vid in sys.argv[1:]:
    lines = []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        d = ROOT / ".work" / wid
        hold = d / "hold"
        hold.mkdir(exist_ok=True)
        for f in d.glob("*.zh.md"):
            a, b = map(int, f.name.split(".")[0].split("-"))
            if not (d / f"{a}-{b}.review.md").exists():
                f.rename(hold / f.name)
        r = man[wid]
        path = zh_path(r["period"], r["author_slug"], wid)
        title = ""
        for m in sorted(d.glob("*.meta.json")):
            title = title or json.loads(m.read_text(encoding="utf-8")).get("title_zh", "")
        run("names", wid)
        run("assemble", wid, "--title-zh", title or r["work_en"], "--author-zh", AUTHORS[wid[:3]], "--status", "reviewed")
        for f in hold.glob("*.zh.md"):
            f.rename(d / f.name)
        rv = path.with_name(f"{wid}.review.md")
        have = rv.read_text(encoding="utf-8")
        for f in sorted(d.glob("*.review.md"), key=lambda p: int(p.name.split("-")[0])):
            t = f.read_text(encoding="utf-8").strip()
            if t not in have:
                have += "\n" + t + "\n"
        rv.write_text(have, encoding="utf-8")
        # 原文切除表
        src = parse_greek.load(wid).units
        table = json.loads(CUTS.read_text(encoding="utf-8")) if CUTS.exists() else []
        meta, units = zh.load(path)
        units = [u for u in units if u[0] >= lo and u[1] <= hi]
        assert units[0][0] == lo and units[-1][1] == hi, (wid, units[0][0], units[-1][1])
        need = {a for a, b, t in units if "〔从略〕" in t}
        for f in d.glob("*.cuts.json"):
            for c in json.loads(f.read_text(encoding="utf-8")):
                n = int(c["unit"])
                if not lo <= n <= hi:
                    continue
                text = src[n - 1].text
                i = text.find(c["start"]); j = text.find(c["end"], max(i, 0))
                if i < 0 or j < 0:
                    print("切除语找不到", wid, n); continue
                row = [wid, n, i, j + len(c["end"])]
                if row not in table:
                    table.append(row)
        CUTS.write_text(json.dumps(table, ensure_ascii=False) + "\n", encoding="utf-8")
        for n in sorted(need - {x[1] for x in table if x[0] == wid}):
            print("缺切除表", wid, n)
        whole = [f"@{a}" + (f"-{b}" if b > a else "") for a, b, t in units if omissions.is_omitted(t.strip())]
        part = sorted({x[1] for x in table if x[0] == wid and lo <= x[1] <= hi})
        missing = [f"@{a}" for a, b, t in units if "暂缺译文" in t]
        t = meta['title_zh']
        name = f"{meta['author_zh']} {t if '《' in t else '《' + t + '》'}({wid})"
        if whole:
            lines.append(f"- {name} 整单元从略：{'、'.join(whole)}。")
        if part:
            lines.append(f"- {name} 单元内部分语句从略：{'、'.join(f'@{n}' for n in part)}。")
        if missing:
            lines.append(f"- {name} 暂缺译文：{'、'.join(missing)}。")
    note = ROOT / "release-notes" / f"{vid}.md"
    if lines:
        note.write_text(f"# {vid} 从略说明\n\n以下各处涉及未成年人、年龄未说明者、亲属之间或强迫性的性内容，原文与译文均不收入，原位置已注明：\n\n"
                        + "\n".join(lines) + "\n", encoding="utf-8")
    print(vid, "完成", len(lines))
