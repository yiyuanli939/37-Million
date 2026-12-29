import sys; sys.path.insert(0,'tools')
import zh
from common import *
man={r['eul_wid']:r for r in read_csv(MANIFEST)}
vols={r['volume']:r for r in read_csv(VOLUMES)}
for v in sys.argv[1:]:
    for wid,lo,hi in parse_parts(vols[v]['parts']):
        r=man[wid]; _,u=zh.load(zh_path(r['period'],r['author_slug'],wid))
        have={n for a,b,t in u if t.strip() for n in range(a,b+1)}
        miss=[n for n in range(lo,hi+1) if n not in have]
        print(v,wid,'缺' if miss else 'ok',miss[:5],len(miss) or '')
