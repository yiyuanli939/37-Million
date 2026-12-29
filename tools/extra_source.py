#!/usr/bin/env python3
"""扩充语料（Open Greek Corpus，固定提交见 source.lock 的 ogc_commit）。

作品号形如 ogc000123。把原文 JSONL 转成与 Eulogikon 相同的 .grc.md（放在 .source/extra/），
之后 parse_greek 按同样方式读取。不改动希腊文字，只做单元的合并与切分：
连续短段并到约 80 词以上，超过 450 词的段落按句末标点切开。
"""
import csv
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OGC = ROOT / ".source" / "ogc"
OUT = ROOT / ".source" / "extra"
REPO = "https://github.com/open-greek/open-greek-corpus"
MANIFEST = ROOT / "extra_manifest.csv"
MERGE_TO, MERGE_MAX, SPLIT_OVER, CHUNK = 80, 300, 450, 250
GREEK = re.compile(r"[Ͱ-Ͽἀ-῿]")


def nwords(text):
    return sum(1 for t in text.split() if GREEK.search(t))


def split_long(text):
    if nwords(text) <= SPLIT_OVER:
        return [text]
    out, buf, n = [], [], 0
    for tok in text.split():
        buf.append(tok)
        n += bool(GREEK.search(tok))
        if (n >= CHUNK and tok[-1] in ".;·;·") or n >= SPLIT_OVER:
            out.append(" ".join(buf))
            buf, n = [], 0
    if buf:
        out.append(" ".join(buf))
    return out


def units(passages):
    """[(locus, text)] -> [(label, text)]"""
    out, buf, loci, n = [], [], [], 0

    def flush():
        nonlocal buf, loci, n
        if buf:
            label = loci[0]
            out.append((label, "\n".join(buf)))
        buf, loci, n = [], [], 0

    for locus, text in passages:
        lines = [l.strip().lstrip("#").strip() for l in text.split("\n")]
        text = "\n".join(l for l in lines if l)
        if not text:
            continue
        for piece in split_long(text):
            w = nwords(piece)
            if n and n + w > MERGE_MAX:
                flush()
            buf.append(piece)
            loci.append(str(locus))
            n += w
            if n >= MERGE_TO:
                flush()
    flush()
    return out


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [(j.get("locus", ""), j.get("text", "")) for j in map(json.loads, f)]


def to_md(row, us):
    head = "\n".join(f'{k}: "{v}"' for k, v in (
        ("title", row["work_en"].replace('"', "'")), ("author", row["author_en"].replace('"', "'")),
        ("eul_wid", row["eul_wid"]), ("source", row["source"]), ("license", row["license"])))
    body = "".join(f"\n### {label}\n{text}\n" for label, text in us)
    return f"---\n{head}\n---\n\n## Text\n{body}"


def rows():
    with open(MANIFEST, encoding="utf-8", newline="") as f:
        return {r["eul_wid"]: r for r in csv.DictReader(f)}


def path_for(wid):
    return OUT / f"{wid}.grc.md"


def fetch(wids):
    commit = next(l.split("=", 1)[1].strip() for l in (ROOT / "source.lock").read_text().splitlines()
                  if l.startswith("ogc_commit="))
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")

    def git(*a):
        subprocess.run(["git", "-C", str(OGC), *a], check=True, env=env)

    meta = rows()
    if not (OGC / ".git").exists():
        OGC.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", REPO, str(OGC)],
                       check=True, env=env)
    if subprocess.run(["git", "-C", str(OGC), "cat-file", "-t", commit], capture_output=True).returncode:
        git("fetch", "-q", "origin", commit)
    sp = OGC / ".git" / "info" / "sparse-checkout"
    old = set(sp.read_text().split()) if sp.exists() else set()
    git("config", "core.sparseCheckout", "true")
    git("config", "core.sparseCheckoutCone", "false")
    sp.parent.mkdir(exist_ok=True)
    new = {f"/data/corpus/{meta[w]['slug']}.jsonl" for w in wids}
    sp.write_text("\n".join(sorted(old | new)) + "\n")
    git("checkout", "-q", "--detach", commit)
    git("sparse-checkout", "reapply")
    OUT.mkdir(parents=True, exist_ok=True)
    for w in wids:
        us = units(read_jsonl(OGC / "data" / "corpus" / f"{meta[w]['slug']}.jsonl"))
        path_for(w).write_text(to_md(meta[w], us), encoding="utf-8")
