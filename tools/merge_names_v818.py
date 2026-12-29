#!/usr/bin/env python3
"""合并 names.tsv 冲突：以 origin/main 为准，只追加本分支新增的专名；异译记下来。"""
import subprocess
from pathlib import Path
def show(n): return subprocess.run(["git","show",f":{n}:glossary/names.tsv"],capture_output=True,text=True,check=True).stdout.split("\n")
base, ours, theirs = show(1), show(2), show(3)
main = {l.split("\t")[0]: l.split("\t")[1] for l in theirs if "\t" in l}
add = []
for l in ours:
    if not l or l in base: continue
    g, z = l.split("\t")[:2]
    if g not in main: add.append(l); main[g] = z
    elif main[g] != z: print("异译", g, "本分支", z, "main", main[g])
Path("glossary/names.tsv").write_text("\n".join([l for l in theirs if l] + add) + "\n", encoding="utf-8")
print("追加", len(add))
