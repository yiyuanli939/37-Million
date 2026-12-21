#!/usr/bin/env python3
"""超长单元按句子切成约 250 词的小节；译文每小节一行，排版时逐节左右对齐。

  tools/pieces.py jobs <wid> <单元…>     # 生成 .work/<wid>/pieces-NN.txt（每个约 6000 词）
  tools/pieces.py assemble <wid> <起>-<止>  # 由 .work/<wid>/pieces-*.zh.txt 组装 .work/<wid>/<起>-<止>.zh.md
"""
import re
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT
import parse_greek

# 这些单元排版时按小节断行
SPLIT_UNITS = {("msa-ab", 1), ("msa-ab", 5)}


def pieces(text, size=250):
    out, cur, n = [], [], 0
    for s in re.split(r"(?<=[.;·:])\s+", " ".join(text.split("\n"))):
        cur.append(s)
        n += len(s.split())
        if n >= size:
            out.append(" ".join(cur))
            cur, n = [], 0
    if cur:
        out.append(" ".join(cur))
    return out


def all_pieces(wid):
    units = parse_greek.load(wid).units
    out = []  # (单元号, 文本)
    for u in units:
        ps = pieces(u.text) if (wid, u.seq) in SPLIT_UNITS else [u.text]
        out += [(u.seq, p) for p in ps]
    return out


def main():
    cmd, wid = sys.argv[1], sys.argv[2]
    d = ROOT / ".work" / wid
    d.mkdir(parents=True, exist_ok=True)
    ps = all_pieces(wid)
    if cmd == "jobs":
        job, words, j = [], 0, 1
        for i, (u, p) in enumerate(ps, 1):
            job.append(f"[[{i}]] {p}")
            words += len(p.split())
            if words >= 6000 or i == len(ps):
                (d / f"pieces-{j:02d}.txt").write_text("\n\n".join(job) + "\n", encoding="utf-8")
                print(f"pieces-{j:02d}.txt", job[0].split()[0], f"[[{i}]]", words)
                job, words, j = [], 0, j + 1
    else:
        lo, hi = map(int, sys.argv[3].split("-"))
        zh = {}
        for f in sorted(d.glob("pieces-*.zh.txt")):
            cur = None
            for line in f.read_text(encoding="utf-8").split("\n"):
                m = re.match(r"\s*\[\[(\d+)\]\]\s*(.*)", line)
                if m:
                    cur = int(m.group(1))
                    zh[cur] = m.group(2)
                elif cur and line.strip():
                    zh[cur] += line.strip()
        missing = [i for i in range(1, len(ps) + 1) if not zh.get(i, "").strip()]
        if missing:
            sys.exit(f"缺小节：{missing[:30]}（共 {len(missing)}）")
        out = []
        for seq in range(lo, hi + 1):
            body = "\n".join(zh[i] for i, (u, _) in enumerate(ps, 1) if u == seq)
            out.append(f"### @{seq}\n{body}\n")
        (d / f"{lo}-{hi}.zh.md").write_text("\n".join(out), encoding="utf-8")
        print("ok", len(ps))


if __name__ == "__main__":
    main()
