#!/usr/bin/env python3
"""按卷合并译名、组装已审校的译文、并回审校记录。用法：tools/assemble_v953.py V0953 ..."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts, zh_path

TITLES = json.loads((ROOT / "tools/titles-v953.json").read_text(encoding="utf-8"))
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}

PG106 = "本书名沿用语料著录，实际内容是《希腊教父全集》第106卷的多种著作（约瑟普斯《备忘录》、《启示录》注、诗作、福音书问答注、礼仪文与圣徒历等），末尾混入一段他书的词汇索引。底本夹有少量拉丁译文，只译希腊文。"
LATIN = "底本混排的拉丁文译文不属希腊原文，原文栏已滤去。"
STEPH = "底本为双栏页面识别，页下校勘记与正文混在同一单元，原文栏照录，译文只译正文。"
EXTRA = {"V0953": LATIN + "约 @369 起底本实为《诗篇注》的序言和第 1–3 篇注，并非本书题名所指著作，照录照译。",
         "V0955": PG106, "V0956": PG106, "V0957": PG106, "V0958": STEPH, "V0959": STEPH,
         "V0964": LATIN, "V0965": LATIN, "V0966": LATIN, "V0967": LATIN}

for vid in sys.argv[1:]:
    om = []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        d = ROOT / ".work" / wid
        segs = sorted((p for p in d.glob("*.zh.md") if lo <= int(p.name.split("-")[0]) <= hi),
                      key=lambda p: int(p.name.split("-")[0]))
        covered = [n for p in segs for a, b, _ in zh.parse(p.read_text(encoding="utf-8"))[1] for n in range(a, b + 1)]
        missing = sorted(set(range(lo, hi + 1)) - set(covered))
        assert not missing, (vid, wid, "缺单元", missing[:10])
        title, author = TITLES[wid]
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", title, "--author-zh", author,
                                     "--status", "reviewed", "--no-doubts"]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True,
                           stdout=subprocess.DEVNULL)
        path = zh_path(man[wid]["period"], man[wid]["author_slug"], wid)
        if wid in ("ogc003369", "ogc001541", "ogc002116", "ogc003448", "ogc003634"):
            t = path.read_text(encoding="utf-8")  # 语法辞书：被讨论的希腊词按例保留
            if "keep_greek: yes" not in t:
                path.write_text(t.replace("\nstatus:", "\nkeep_greek: yes\nstatus:", 1), encoding="utf-8")
        rv = path.with_name(f"{wid}.review.md")
        text = rv.read_text(encoding="utf-8")
        for p in segs:
            rng = p.name.split(".")[0]
            head = f"## @{rng.replace('-', '–')}"
            if head in text:
                continue
            notes = []
            f = d / f"{rng}.review.md"
            assert f.exists(), (vid, wid, rng, "未审校")
            notes.append(f.read_text(encoding="utf-8").strip())
            m = d / f"{rng}.meta.json"
            try:
                for x in json.loads(m.read_text(encoding="utf-8")).get("doubts", []):
                    notes.append(f"- 存疑 @{x.get('unit')}：{x.get('note')}")
            except (OSError, ValueError, AttributeError):
                pass
            text += f"{head}\n" + "\n".join(notes) + "\n\n"
        rv.write_text(text, encoding="utf-8")
        for a, b, t in zh.load(path)[1]:
            if a >= lo and b <= hi and ("本书从略" in t or "〔从略〕" in t or "暂缺译文" in t):
                om.append(f"《{title.split('（')[0]}》@{a}" + ("（暂缺译文）" if "暂缺译文" in t else ""))
    cuts = []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        for f in (ROOT / ".work" / wid).glob("*.cuts.json"):
            if lo <= int(f.name.split("-")[0]) <= hi:
                cuts += json.loads(f.read_text(encoding="utf-8"))
    if cuts:
        (ROOT / "tools" / f"cuts-{vid}.json").write_text(json.dumps(cuts, ensure_ascii=False), encoding="utf-8")
    note = "**底本说明**：底本为 OCR 识别文本，错字、脱漏和版面杂质较多；译文按可通的读法处理，页下校勘记和版面杂质未译。" + EXTRA.get(vid, "")
    if om:
        note += ("\n\n**未翻译部分**：本卷中涉及未成年人或年龄不明者、亲属之间、强迫等情形的性内容，以及暂缺译文处，"
                 f"书中原位置注明。共 {len(om)} 个单元：" + "、".join(om) + "。")
    (ROOT / "release-notes" / f"{vid}.md").write_text(note + "\n", encoding="utf-8")
    print(vid, "完成，从略/暂缺", len(om))
