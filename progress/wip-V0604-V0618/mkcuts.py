import json,glob,sys,unicodedata
from pathlib import Path
sys.path.insert(0,'tools'); import parse_greek
out=Path('tools/cuts-V0604-V0618.json')
cur=json.loads(out.read_text()) if out.exists() else []
have={tuple(x) for x in cur}
bad=[]
for f in sorted(glob.glob('.work/*/*.meta.json')):
    wid=f.split('/')[1]
    try: m=json.loads(Path(f).read_text())
    except Exception: continue
    for c in m.get('cuts') or []:
        t=parse_greek.load(wid).units[c['unit']-1].text
        i=t.find(c['from']); j=t.find(c['to'],i) if i>=0 else -1
        if j<0: bad.append((wid,c['unit'],c['from'],c['to'])); continue
        x=(wid,c['unit'],i,j+len(c['to']))
        if x not in have: cur.append(list(x)); have.add(x)
out.write_text(json.dumps(cur,ensure_ascii=False))
print(len(cur),'cuts; 未匹配',bad)
