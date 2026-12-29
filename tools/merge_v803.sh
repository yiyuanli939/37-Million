#!/bin/sh
# 解决与 main 的 names.tsv / releases.txt 冲突（取并集）后提交
python3 tools/union649.py
o=$(mktemp); git show HEAD:releases.txt > "$o"; git show MERGE_HEAD:releases.txt > releases.txt; grep -vxF -f releases.txt "$o" >> releases.txt; rm "$o"
git add glossary/names.tsv releases.txt
[ -z "$(git ls-files -u)" ] || { git ls-files -u; exit 1; }
git commit -qm "合并 origin/main

Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01CbntvrhDkCSwfBj8G832nP"
