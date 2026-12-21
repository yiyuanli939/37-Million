#!/usr/bin/env python3
"""按单元范围切审校段并并回（支持作品只译了中间一段的情况，如跨分支的 cto-aj）。

  tools/review_range.py split <wid> <起>-<止> [--words 8000]
  tools/review_range.py merge <wid>
"""
import argparse, glob, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import zh
from review_split import ROOT, WORK, target, key


def split(wid, lo, hi, words):
    p = target(wid)
    _, units = zh.load(p)
    out = subprocess.run([sys.executable, str(ROOT / "tools/batch.py"), "review-prompts", wid,
                          f"{lo}-{hi}", "--words", str(words)], capture_output=True, text=True, check=True).stdout
    rv = WORK / wid / "rv"
    rv.mkdir(parents=True, exist_ok=True)
    full, rvm = str(p), str(p.with_suffix("").with_suffix(".review.md"))
    for j in json.loads(out[out.index("["):]):
        s, e = j["start"], j["end"]
        sl = [u for u in units if u[0] >= s and u[1] <= e]
        seg = rv / f"{s}-{e}.zh.md"
        seg.write_text("".join(f"### @{a}" + (f"-{b}" if b != a else "") + f"\n{t.strip()}\n\n"
                               for a, b, t in sl), encoding="utf-8")
        pr = j["prompt"].replace(f"python3 {ROOT}/tools/check.py {full}",
                                 f"python3 {ROOT}/tools/check_segment.py {wid} {s}-{e} {seg}")
        pr = pr.replace(full, str(seg)).replace(rvm, str(rv / f"{s}-{e}.review.md"))
        pr = pr.replace("（追加，不要覆盖已有内容）", "（新建此文件）")
        f = WORK / f"rv-{wid}-{s}-{e}.md"
        f.write_text(pr, encoding="utf-8")
        print(f)


def merge(wid):
    """把已写出审校记录的段并回 texts/，并把用过的段移走，避免重复并入。"""
    p = target(wid)
    meta, units = zh.load(p)
    rv = WORK / wid / "rv"
    done = rv / "done"
    done.mkdir(exist_ok=True)
    log = p.with_suffix("").with_suffix(".review.md")
    txt = log.read_text(encoding="utf-8") if log.exists() else f"# 审校记录（{wid}）\n"
    n = 0
    for note in sorted(glob.glob(str(rv / "*.review.md")), key=key):
        note = Path(note)
        seg = rv / note.name.replace(".review.md", ".zh.md")
        new = zh.parse(seg.read_text(encoding="utf-8"))[1]
        lo, hi = new[0][0], new[-1][1]
        assert all(y[0] == x[1] + 1 for x, y in zip(new, new[1:])), seg
        units = sorted([u for u in units if u[1] < lo or u[0] > hi] + new)
        txt += "\n" + note.read_text(encoding="utf-8").strip() + "\n"
        note.rename(done / note.name)
        seg.rename(done / seg.name)
        n += 1
    p.write_text(zh.render(meta, units), encoding="utf-8")
    log.write_text(txt, encoding="utf-8")
    print(p, n)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["split", "merge"])
    ap.add_argument("wid")
    ap.add_argument("range", nargs="?")
    ap.add_argument("--words", type=int, default=8000)
    a = ap.parse_args()
    if a.cmd == "split":
        split(a.wid, *map(int, a.range.split("-")), a.words)
    else:
        merge(a.wid)
