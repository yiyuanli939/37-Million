#!/usr/bin/env python3
"""按 glossary/renames.tsv 把译文里的旧译名改成定名。

只有当某个对齐单元的希腊原文里出现了该专名时，才改该单元的译文，
避免误改同名异译字串（例如别人名字里恰好含有旧译）。

  tools/apply_names.py --all            # 处理 texts/ 下全部译文
  tools/apply_names.py <zh.md> ...      # 处理指定文件
  tools/apply_names.py --all --dry-run  # 只统计，不写

需要先用 tools/fetch_source.py 检出相应原文。
"""
import argparse
import collections
import csv
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import ROOT
import parse_greek
import zh

RENAMES = ROOT / "glossary" / "renames.tsv"
NAMES = ROOT / "glossary" / "names.tsv"
# 希腊专名的常见词尾；去掉后按词干匹配各个变格
ENDING = re.compile(r"(ευσ|εισ|ουσ|ων|ωσ|οσ|ησ|ασ|ισ|υσ|εσ|ον|οι|αι|η|α|ω)$")


def plain(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).replace("ς", "σ")


def stem(name):
    """返回 (词干, 是否要求首字母大写)。拉丁文专名原样匹配。"""
    word = max(plain(name).split(), key=len)
    s = word.lower()
    cut = ENDING.sub("", s)
    if len(cut) >= 3:
        s = cut
    elif len(s) >= 4:
        s = s[:3]  # 短名（Ἠιών 之类）也要能匹配各变格
    if len(s) > 3 and s[-1] in "ξψ":
        s = s[:-1]
    return s, word[:1].isupper()


def load_rules():
    rules = []
    with open(RENAMES, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            # 括注只是译名表里区分同名用的，不写进正文
            old, new = (re.sub(r"（.*?）", "", r[k]) for k in ("旧译", "新译"))
            # 只差"山、河、节"之类通名的不改正文；单字旧译太容易误伤
            if len(old) < 2 or old in new or new in old:
                continue
            rules.append((*stem(r["希腊文"]), old, new))
    return sorted(rules, key=lambda r: -len(r[2]))


def load_canonical():
    with open(NAMES, encoding="utf-8") as f:
        out = {re.sub(r"（.*?）", "", l.split("\t")[1]) for l in f.read().split("\n")[1:] if "\t" in l}
    return out


def replace(body, old, new, canon):
    """替换 old；落在某个更长的定名内部的不动。"""
    spans = []
    for name in canon[old]:
        spans += [m.span() for m in re.finditer(re.escape(name), body)]
    count = 0

    def sub(m):
        nonlocal count
        if any(a <= m.start() and m.end() <= b for a, b in spans):
            return m.group()
        count += 1
        return new

    return re.sub(re.escape(old), sub, body), count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    files = sorted((ROOT / "texts").rglob("*.zh.md")) if a.all else [Path(f) for f in a.files]
    rules = load_rules()
    names = load_canonical()
    canon = {old: [n for n in names if old in n and n != old] for _, _, old, _ in rules}
    total, changed, stats = 0, [], collections.Counter()
    for f in files:
        meta, units = zh.load(f)
        wid = meta.get("eul_wid") or f.name.split(".")[0]
        src = None
        text = f.read_text(encoding="utf-8")
        if not any(old in text for _, _, old, _ in rules):
            continue
        src = parse_greek.load(wid).units
        blocks = re.split(r"(?m)^(?=### @)", text)
        n_file = 0
        for i, block in enumerate(blocks):
            m = re.match(r"### @(\d+)(?:-(\d+))?[^\n]*\n", block)
            if not m:
                continue
            head, body = block[:m.end()], block[m.end():]
            hit = [r for r in rules if r[2] in body]
            if not hit:
                continue
            greek = " ".join(u.text for u in src[int(m[1]) - 1:int(m[2] or m[1])])
            words = {(w[0].isupper(), w.lower()) for w in re.findall(r"[^\W\d_]+", plain(greek))}
            for s, cap, old, new in hit:
                if old not in body:
                    continue
                if not any(w.startswith(s) and len(w) <= len(s) + 5 and (up or not cap) for up, w in words):
                    continue
                body, c = replace(body, old, new, canon)
                n_file += c
                if c:
                    stats[f"{old}→{new}"] += c
            blocks[i] = head + body
        if n_file:
            total += n_file
            changed.append(f)
            if not a.dry_run:
                f.write_text("".join(blocks), encoding="utf-8")
    for k, v in stats.most_common(40):
        print(f"{v:5d}  {k}")
    print(f"改动 {total} 处，{len(changed)} 个文件")


if __name__ == "__main__":
    main()
