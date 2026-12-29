#!/usr/bin/env python3
"""合并 main 时解决 releases.txt 和 glossary/*.tsv 冲突：以对方为底，追加本方新增行。"""
import subprocess, sys
for f in sys.argv[1:]:
    get = lambda n: subprocess.run(["git", "show", f":{n}:{f}"], capture_output=True, text=True).stdout.split("\n")
    base, ours, theirs = get(1), get(2), get(3)
    if not any(theirs) or not any(ours):
        sys.exit(f"{f}：没有冲突阶段可读（已被 git add？），未改动")
    key = (lambda l: l.split("\t")[0]) if f.endswith(".tsv") else (lambda l: l)
    have = {key(l) for l in theirs}
    seen = set(base)
    out = [l for l in theirs if l] + [l for l in ours if l and l not in seen and key(l) not in have]
    open(f, "w", encoding="utf-8", newline="").write("\n".join(out) + "\n")
    subprocess.run(["git", "add", f], check=True)
