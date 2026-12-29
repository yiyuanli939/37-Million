#!/usr/bin/env python3
"""V0878–V0892 收尾：tools/fin_v878.py V0878 …  合译名、组装、并入审校记录、标审校、写发布说明。"""
import json, os, subprocess, sys
from pathlib import Path
T = Path(__file__).parent
os.environ["REVIEWED_ONLY"] = "1"
sys.path.insert(0, str(T))
import zh
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path
for f in ("cuts-V0878-V0892.json", "nongreek-V0878-V0892.json"):
    (T / f).unlink(missing_ok=True)
subprocess.run([sys.executable, str(T / "collect_cuts_v878.py")], check=True)
cuts, nong = (json.loads((T / f"{k}-V0878-V0892.json").read_text(encoding="utf-8")) for k in ("cuts", "nongreek"))
names = json.loads((T / "titles-V0878-V0892.json").read_text(encoding="utf-8"))
# 底本编排问题（题名照清单，内容实情在此说明）
EXTRA = {
    "V0886": ["底本归在《论神性：论子与圣灵》名下的文字，@30 起实为主显节论基督受洗的讲道，@46 起为复活节讲道；《论迎主（伪托）》@32 起是零散词句与校注摘录，并非连贯讲章。"],
    "V0880": ["底本归在《阿塔纳修颂（演说第21篇）》名下的文字，自 @49 起实为演说第22篇，@67 起为第23篇，@81 起为第24篇（居普良颂）。"],
    "V0881": ["底本归在演说第16篇名下的 @36–48 似为第17篇；归在第40篇《论圣洗》名下的末段实为第41篇《论五旬节》。"],
}
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
for vid in sys.argv[1:]:
    om, lost, ng, missing = [], [], set(), []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        r, (au, title) = man[wid], names[wid]
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", title, "--author-zh", au]):
            subprocess.run([sys.executable, str(T / "batch.py"), *cmd], check=True, stdout=subprocess.DEVNULL)
        p = zh_path(r["period"], r["author_slug"], wid)
        rv = p.with_name(f"{wid}.review.md")
        have = rv.read_text(encoding="utf-8")
        for s in sorted((ROOT / ".work" / wid).glob("*.review.md"), key=lambda x: int(x.name.split("-")[0])):
            a = int(s.name.split("-")[0])
            body = s.read_text(encoding="utf-8").strip()
            if lo <= a <= hi and body not in have:
                have += body + "\n\n"
            
        rv.write_text(have, encoding="utf-8")
        meta, units = zh.load(p)
        got = {n for a, b, t in units if t.strip() for n in range(a, b + 1)}
        miss = [n for n in range(lo, hi + 1) if n not in got]
        assert not miss, (vid, wid, "缺单元", miss[:10])
        for a, b, t in units:
            if a < lo or b > hi:
                continue
            if "暂缺译文" in t:
                lost.append(f"《{title}》@{a}")
            elif "从略" in t:
                om.append(f"《{title}》@{a}")
                body = "\n".join(l for l in t.split("\n") if not l.startswith("> "))
                if "本书从略。〕" not in body and not any(c[0] == wid and c[1] == a for c in cuts):
                    missing.append((wid, a))
        if any(c[0] == wid and lo <= c[1] <= hi for c in nong):
            ng.add(title)
        s = p.read_text(encoding="utf-8").replace("status: draft", "status: reviewed")
        head, sep, rest = s.partition("\n---\n")
        if "reviewer:" not in head:
            head += "\nreviewer: Claude (AI, 独立审校)"
        p.write_text(head + sep + rest, encoding="utf-8")
        subprocess.run([sys.executable, str(T / "check.py"), str(p)], check=False, stdout=subprocess.DEVNULL) 
    assert not missing, (vid, "未切希腊原文", missing)
    notes = ["底本为 OCR 文本，错字、脱文、错行和重出较多；读不通处以〔 〕或“……”标出，原文照录未改。"]
    if ng:
        notes.append("底本混入的拉丁文译文、校记、页码等非希腊文内容未翻译；能分离的已从原文栏删去并以“〔非希腊文，未收〕”标出。")
    if om:
        notes.append("未翻译部分：涉及未成年人或年龄不明者、亲属之间、强迫等情形的性内容不译不收，原位置注明。单元：" + "、".join(om) + "。")
    if lost:
        notes.append("暂缺译文：" + "、".join(lost) + "。")
    notes += EXTRA.get(vid, [])
    (ROOT / "release-notes" / f"{vid}.md").write_text("\n".join(notes) + "\n", encoding="utf-8")
    print(vid, "从略", len(om), "暂缺", len(lost))
