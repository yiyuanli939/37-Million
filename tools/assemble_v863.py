#!/usr/bin/env python3
"""V0863–V0877：按卷合并切除表、译名，组装译文。用法：tools/assemble_v863.py V0863 ..."""
import json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT, VOLUMES, read_csv, parse_parts
import parse_greek
import zh
titles = dict(l.split("\t") for l in (ROOT / "tools/titles-V0863-V0877.tsv").read_text(encoding="utf-8").split("\n") if l)
def author(wid):
    n = int(wid[3:])
    return ("塞琉西亚的巴西尔" if n < 607 else "凯撒里亚的巴西尔" if n < 700
            else "耶路撒冷的西里尔" if n < 934 else "亚历山大里亚的西里尔")
cf = ROOT / "tools/cuts-V0863-V0877.json"
for vid in sys.argv[1:]:
    for wid, lo, hi in parse_parts({r["volume"]: r for r in read_csv(VOLUMES)}[vid]["parts"]):
        cuts = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else []
        cuts = [c for c in cuts if not (c[0] == wid and lo <= c[1] <= hi)]
        for f in (ROOT / ".work" / wid).glob("*.cuts.json"):
            cuts += [c for c in json.loads(f.read_text(encoding="utf-8")) if c[0] == wid and lo <= c[1] <= hi]
        for cmd in (["names", wid], ["assemble", wid, "--title-zh", titles[wid], "--author-zh", author(wid)]):
            subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), *cmd], check=True,
                           env={**os.environ, "ASSEMBLE_UPTO": str(hi)})
        # 切除表：按定稿译文区分性内容从略与非希腊文杂质（后者第五项记 "n"）
        _, units = zh.load(next((ROOT / "texts").glob(f"*/*/{wid}.zh.md")))
        text_of = {n: t for a, b, t in units for n in range(a, b + 1)}
        src = parse_greek.load(wid).units
        out = []
        for c in {tuple(c[:4]) for c in cuts}:
            w, u, i, j = c
            if w == wid and lo <= u <= hi:
                seg = src[u - 1].text[i:j]
                greek = len(re.findall("[\u0370-\u03ff\u1f00-\u1fff]", seg))
                if not ("从略" in text_of[u] and greek > len(re.findall("[A-Za-z]", seg))):
                    c = (*c, "n")
            out.append(list(c))
        keep = [c for c in (json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else [])
                if not (c[0] == wid and lo <= c[1] <= hi)]
        new = [c for c in out if c[0] == wid and lo <= c[1] <= hi]
        cf.write_text(json.dumps(sorted(keep + new), ensure_ascii=False) + "\n", encoding="utf-8")
        # 段审校记录并入作品审校记录
        texts = next((ROOT / "texts").glob(f"*/*/{wid}.zh.md"))
        rv = texts.with_name(f"{wid}.review.md")
        for f in sorted((ROOT / ".work" / wid).glob("*.review.md"), key=lambda p: int(p.name.split("-")[0])):
            a = int(f.name.split("-")[0])
            body = f.read_text(encoding="utf-8").strip()
            if lo <= a <= hi and body not in rv.read_text(encoding="utf-8"):
                with open(rv, "a", encoding="utf-8") as o:
                    o.write(body + "\n\n")
