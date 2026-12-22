#!/bin/sh
# 解决与 origin/main 合并时 names.tsv / releases.txt 的冲突：以 main 为准，只追加本分支新增条目。
python3 - <<'PY'
import subprocess
def g(r,f): return subprocess.run(['git','show',f'{r}:{f}'],capture_output=True,text=True,check=True).stdout.rstrip('\n').split('\n')
m=g('MERGE_HEAD','glossary/names.tsv'); seen={l.split('\t')[0] for l in m}
m+=[l for l in g('HEAD','glossary/names.tsv') if l.split('\t')[0] not in seen]
open('glossary/names.tsv','w').write('\n'.join(m)+'\n')
m=g('MERGE_HEAD','releases.txt'); m+=[l for l in g('HEAD','releases.txt') if l not in m and not l.startswith('#') and l]
open('releases.txt','w').write('\n'.join(m)+'\n')
PY
