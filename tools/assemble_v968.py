#!/usr/bin/env python3
"""按卷合并译名、组装已审校的译文、并回审校记录。用法：tools/assemble_v968.py V0968 ..."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh
from common import ROOT, MANIFEST, VOLUMES, read_csv, parse_parts, zh_path

TITLES = json.loads((ROOT / "tools/titles-v968.json").read_text(encoding="utf-8"))
man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
vols = {r["volume"]: r for r in read_csv(VOLUMES)}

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
        if wid in ("ogc003464", "ogc003905", "ogc003906", "ogc003848", "ogc003852", "ogc003856", "ogc003138", "ogc003139", "ogc001196", "ogc003933"):
            t = path.read_text(encoding="utf-8")  # 古注：词头与被讨论的希腊词按例保留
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
                om.append(f"{title} @{a}" + ("（暂缺译文）" if "暂缺译文" in t else ""))
    cuts = []
    for wid, lo, hi in parse_parts(vols[vid]["parts"]):
        for f in (ROOT / ".work" / wid).glob("*.cuts.json"):
            if lo <= int(f.name.split("-")[0]) <= hi:
                cuts += json.loads(f.read_text(encoding="utf-8"))
    if cuts:
        (ROOT / "tools" / f"cuts-{vid}.json").write_text(json.dumps(cuts, ensure_ascii=False), encoding="utf-8")
    note = ("**关于底本**：本卷底本为 OCR 识别文本，可能有错字、脱漏，存疑处记在审校记录中，希腊原文未改动。"
            "底本中混入的拉丁文译文、校注等非希腊文内容不属原作，原文栏已滤去。\n")
    if om:
        note += ("\n**未翻译部分**：本卷中涉及未成年人或年龄不明者、亲属之间、强迫等情形的性内容，以及暂缺译文处，"
                 f"书中原位置注明。共 {len(om)} 个单元：" + "、".join(om) + "。\n")
    (ROOT / "release-notes" / f"{vid}.md").write_text(note, encoding="utf-8")
    print(vid, "完成，从略/暂缺", len(om))
