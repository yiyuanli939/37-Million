#!/usr/bin/env python3
"""本线程收尾：tools/fin_v983.py V0983  核对从略与切除一致、标审校、写发布说明。"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}
cuts = json.loads((ROOT / "tools/cuts-V0983-V0997.json").read_text(encoding="utf-8"))
for vid in sys.argv[1:]:
    om, missing = [], []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        r = man[wid]
        p = zh_path(r["period"], r["author_slug"], wid)
        meta, units = zh.load(p)
        units_in = [(a, b, t) for a, b, t in units if a >= lo and b <= hi]
        assert units_in[-1][1] == hi, (vid, "覆盖不足", units_in[-1][1])
        for a, b, t in units_in:
            if "暂缺译文" in t:
                om.append(f"《{meta['title_zh']}》@{a}（暂缺译文）")
            elif "本书从略" in t or "〔从略〕" in t or "此处从略" in t:
                om.append(f"《{meta['title_zh']}》@{a}")
                body = "\n".join(l for l in t.split("\n") if not l.startswith("> "))
                if "本书从略。〕" not in body and not any(c[0] == wid and c[1] == a for c in cuts):
                    missing.append(a)
        s = p.read_text(encoding="utf-8").replace("status: draft", "status: reviewed")
        head, sep, rest = s.partition("\n---\n")
        if "reviewer:" not in head:
            head += "\nreviewer: Claude (AI, 独立审校)"
        p.write_text(head + sep + rest, encoding="utf-8")
    assert not missing, (vid, "未切希腊原文", missing)
    if om:
        (ROOT / "release-notes" / f"{vid}.md").write_text(
            "**未翻译部分**：本卷中涉及未成年人或年龄不明者、亲属之间、强迫等情形的性内容未翻译、不收入，"
            f"对应希腊原文一并删去，书中原位置注明。共涉及 {len(om)} 个单元：" + "、".join(om) + "。\n", encoding="utf-8")
    print(vid, len(om))
