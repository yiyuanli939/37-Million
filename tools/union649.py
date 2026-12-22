#!/usr/bin/env python3
"""names.tsv 合并冲突：以 main 为准，补上本分支新增的希腊名。"""
import subprocess
def rows(ref):
    return subprocess.run(["git", "show", f"{ref}:glossary/names.tsv"], capture_output=True, text=True, check=True).stdout.rstrip("\n").split("\n")
ours, theirs = rows(":2"[1:] if False else "HEAD"), rows("MERGE_HEAD")
have = {l.split("\t")[0] for l in theirs}
add = [l for l in ours if l.split("\t")[0] not in have]
open("glossary/names.tsv", "w", encoding="utf-8").write("\n".join(theirs + add) + "\n")
print(len(add), "行新增")
