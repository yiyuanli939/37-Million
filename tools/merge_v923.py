#!/usr/bin/env python3
"""合并冲突：releases.txt、names.tsv 同 merge_resolve_v818；同一作品分属多卷时，译文按单元取并集，审校记录两份相接。"""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zh
from common import ROOT
def show(n, f):
    return subprocess.run(["git", "show", f":{n}:{f}"], capture_output=True, text=True).stdout
bad = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"], capture_output=True, text=True, check=True).stdout.split()
for f in bad:
    if f.endswith(".zh.md"):
        (m1, a), (m2, b) = zh.parse(show(2, f)), zh.parse(show(3, f))
        have = {n for x, y, _ in a for n in range(x, y + 1)}
        units = sorted(a + [u for u in b if not have.intersection(range(u[0], u[1] + 1))])
        (ROOT / f).write_text(zh.render({**m2, **m1}, units), encoding="utf-8")
    elif f.endswith(".review.md"):
        ours, theirs = show(2, f), show(3, f)
        (ROOT / f).write_text(theirs.rstrip("\n") + "\n\n" + "\n".join(ours.split("\n")[1:]).lstrip("\n"), encoding="utf-8")
    elif f == "releases.txt":
        base, ours, theirs = (show(n, f).rstrip("\n").split("\n") for n in (1, 2, 3))
        (ROOT / f).write_text("\n".join(theirs + [l for l in ours if l not in base and l not in theirs]) + "\n", encoding="utf-8")
    elif f == "glossary/names.tsv":
        subprocess.run([sys.executable, "tools/merge_names_v818.py"], check=True)
    else:
        sys.exit(f"无法自动解决：{f}")
    subprocess.run(["git", "add", f], check=True)
