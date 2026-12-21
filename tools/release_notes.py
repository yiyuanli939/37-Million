#!/usr/bin/env python3
"""按译文生成 release-notes/<卷>.md（列出本卷未译、从略之处）。

  tools/release_notes.py V0099 [...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import zh
from build_volume import OMITTED
from common import MANIFEST, ROOT, VOLUMES, parse_parts, read_csv, zh_path


def main(vids):
    man = {r["eul_wid"]: r for r in read_csv(MANIFEST)}
    vols = {v["volume"]: v for v in read_csv(VOLUMES)}
    for vid in vids:
        lines = []
        for wid, lo, hi in parse_parts(vols[vid]["parts"]):
            r = man[wid]
            meta, units = zh.load(zh_path(r["period"], r["author_slug"], wid))
            name = f"{meta.get('author_zh', '')}《{meta.get('title_zh', wid)}》"
            tag = lambda a, b: f"@{a}" + (f"-{b}" if b != a else "")
            units = [u for u in units if u[0] >= lo and u[1] <= hi]
            body = lambda t: "\n".join(l for l in t.split("\n") if not l.startswith("> ")).strip()
            om = [tag(a, b) for a, b, t in units if body(t) == OMITTED]
            if om:
                lines.append(f"- {name} {'、'.join(om)}：涉及未成年人的情色内容，原文与译文均从略。")
            mix = [tag(a, b) for a, b, t in units if OMITTED in t and body(t) != OMITTED]
            if mix:
                lines.append(f"- {name} {'、'.join(mix)}：其中涉及未成年人情色内容的语句未译，该单元希腊原文整段从略。")
            part = [tag(a, b) for a, b, t in units
                    if any(l.startswith("> ") and "未译" in l for l in t.split("\n"))]
            if part:
                lines.append(f"- {name} {'、'.join(part)}：个别整理者文字或无法读通之处未译，见当页注。")
            if meta.get("omission_note"):
                lines.append(f"- {name}：{meta['omission_note']}。")
        f = ROOT / "release-notes" / f"{vid}.md"
        if lines:
            f.parent.mkdir(exist_ok=True)
            f.write_text("未译部分说明：\n" + "\n".join(lines) + "\n", encoding="utf-8")
            print(vid, len(lines))


if __name__ == "__main__":
    main(sys.argv[1:])
