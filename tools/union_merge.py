#!/usr/bin/env python3
"""合并冲突时取并集：names.tsv 按希腊文去重（保留 main 一侧），releases.txt 按整行去重。"""
import subprocess, sys
for f in ("glossary/names.tsv", "releases.txt"):
    def show(n):
        r = subprocess.run(["git", "show", f":{n}:{f}"], capture_output=True, text=True)
        return r.stdout.splitlines()
    base, ours, theirs = show(1), show(2), show(3)
    if not ours or not theirs:
        continue
    key = (lambda l: l.split("\t")[0]) if f.endswith("tsv") else (lambda l: l)
    seen = {key(l) for l in theirs}
    bk = {key(l) for l in base}
    out = list(theirs)
    for l in ours:
        if key(l) not in seen and (key(l) not in bk):
            out.append(l); seen.add(key(l))
    open(f, "w", encoding="utf-8").write("\n".join(out) + "\n")
    subprocess.run(["git", "add", f], check=True)
    print(f, len(theirs), "->", len(out))
