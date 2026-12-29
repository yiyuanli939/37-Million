#!/usr/bin/env python3
"""合并冲突：releases.txt 取并集；names.tsv 以 main 为准追加本分支新增。其他文件冲突则报错。"""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
bad = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"], capture_output=True, text=True, check=True).stdout.split()
if set(bad) - {"releases.txt", "glossary/names.tsv"}:
    sys.exit(f"无法自动解决：{bad}")
if "releases.txt" in bad:
    show = lambda n: subprocess.run(["git", "show", f":{n}:releases.txt"], capture_output=True, text=True, check=True).stdout.rstrip("\n").split("\n")
    base, ours, theirs = show(1), show(2), show(3)
    (ROOT / "releases.txt").write_text("\n".join(theirs + [l for l in ours if l not in base and l not in theirs]) + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "releases.txt"], check=True)
if "glossary/names.tsv" in bad:
    subprocess.run([sys.executable, "tools/merge_names_v818.py"], check=True)
    subprocess.run(["git", "add", "glossary/names.tsv"], check=True)
